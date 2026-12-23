#!/usr/bin/env python3
"""Extra demo data for the tutorial videos: a Git project with history and a folder with one of everything.

Usage: demo_extras.py <demo-home>   (a home made by make_demo_data.py, which also calls this at the end)

  Projects/plant-tracker      five commits, a remote, a branch, and a realistic set of open changes
  Projects/api-server/access  three days of web server logs, two of them gzipped
  Desktop/Kitchen renovation  Markdown with a diagram, CSV, SVG, RTF, PDF, JSON, a photo and a zip
"""
import gzip
import os
import random
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance

NOW = time.time()


def main(home):
    kitchen(home)
    plants(home)
    web_logs(home)


def web_logs(home):
    """Three days of web server logs, rotated and compressed the way logrotate does it."""
    r = random.Random(77)
    pages = ["/", "/products", "/products/oak-table", "/products/desk-lamp", "/cart", "/checkout", "/images/logo.svg"]
    for age, name in enumerate(["access.log", "access.log.1.gz", "access.log.2.gz"]):
        t, rows = NOW - (age + 1) * 86400, []
        while t < NOW - age * 86400 - 60:
            page = r.choice(pages)
            pay = page == "/checkout"
            status = r.choice([500, 502, 200]) if pay and r.random() < .5 else r.choice([200] * 12 + [304, 404])
            when = time.strftime("%d/%b/%Y:%H:%M:%S +0000", time.gmtime(t))
            rows.append(f'192.0.2.{r.randint(1, 254)} - - [{when}] "{"POST" if pay else "GET"} {page} HTTP/1.1" '
                        f'{status} {r.randint(300, 9000)}')
            t += r.randint(200, 700)
        path = write(home / "Projects/api-server/access" / name, "\n".join(rows) + "\n", age)
        if name.endswith(".gz"):
            path.write_bytes(gzip.compress(path.read_bytes(), mtime=0))
            os.utime(path, (NOW - age * 86400,) * 2)


def write(path, text, days_ago=1.0):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    t = NOW - days_ago * 86400
    os.utime(path, (t, t))
    return path


def leaf_picture(path, size, leaves, pot):
    im = Image.new("RGB", size, (236, 241, 230))
    d = ImageDraw.Draw(im)
    w, h = size
    d.rectangle([0, h * .82, w, h], fill=(206, 190, 166))
    d.polygon([(w * .36, h * .6), (w * .64, h * .6), (w * .6, h * .9), (w * .4, h * .9)], fill=pot)
    d.line([(w * .5, h * .62), (w * .5, h * .22)], fill=(62, 104, 66), width=max(4, w // 90))
    for i in range(leaves):
        y = h * (.55 - i * .33 / leaves)
        side = 1 if i % 2 else -1
        a, b = sorted((w * .5, w * .5 + side * w * .19))
        d.ellipse([a, y - h * .06, b, y + h * .035], fill=(74 + i * 9, 138 + i * 8, 84))
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path)


PLANTS_TS = """import { daysBetween } from "./dates";

export interface Plant {
  name: string;
  lastWatered: Date;
  everyDays: number;
}

/** Plants that need water today, thirstiest first. */
export function thirsty(plants: Plant[], today: Date): Plant[] {
  return plants
    .filter((p) => daysBetween(p.lastWatered, today) >= p.everyDays)
    .sort((a, b) => a.everyDays - b.everyDays);
}

export function label(plant: Plant): string {
  return plant.name + " (every " + plant.everyDays + " days)";
}
"""
PLANTS_TS_NEW = """import { daysBetween } from "./dates";

export interface Plant {
  name: string;
  room: string;
  lastWatered: Date;
  everyDays: number;
}

/** How many days late a plant is. Negative means it can still wait. */
export function overdue(plant: Plant, today: Date): number {
  return daysBetween(plant.lastWatered, today) - plant.everyDays;
}

/** Plants that need water today, most overdue first. */
export function thirsty(plants: Plant[], today: Date): Plant[] {
  return plants
    .filter((p) => overdue(p, today) >= 0)
    .sort((a, b) => overdue(b, today) - overdue(a, today));
}

export function label(plant: Plant): string {
  return `${plant.name}, ${plant.room} (every ${plant.everyDays} days)`;
}
"""
CSS = """:root {
  --leaf: #3f7d4e;
  --soil: #6b4f3a;
}

.plant {
  display: grid;
  gap: 8px;
  padding: 12px;
  border-radius: 6px;
}

.plant.thirsty {
  border: 2px solid var(--soil);
}
"""


def plants(home):
    repo = home / "Projects" / "plant-tracker"
    remote = home / ".remotes" / "plant-tracker.git"
    for d in (repo, remote):
        shutil.rmtree(d, ignore_errors=True)
    remote.parent.mkdir(parents=True, exist_ok=True)
    (home / ".gitconfig").write_text("[user]\n\tname = Demo\n\temail = demo@example.com\n"
                                     "[init]\n\tdefaultBranch = main\n[push]\n\tautoSetupRemote = true\n")

    def git(*args, days_ago=0.0, cwd=repo):
        stamp = f"{int(NOW - days_ago * 86400)} +0000"
        env = dict(os.environ, HOME=str(home), GIT_CONFIG_NOSYSTEM="1", GIT_AUTHOR_DATE=stamp, GIT_COMMITTER_DATE=stamp)
        subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True)

    repo.mkdir(parents=True)
    git("init", "-q", "-b", "main")
    write(repo / "README.md", "# Plant tracker\n\nReminds you which plants need water today.\n", 30)
    write(repo / ".gitignore", "node_modules/\ndist/\n", 30)
    git("add", "."), git("commit", "-qm", "Start the plant tracker", days_ago=30)
    write(repo / "src/dates.ts", "const DAY = 86_400_000;\n\nexport function daysBetween(a: Date, b: Date): number {\n"
          "  return Math.floor((b.getTime() - a.getTime()) / DAY);\n}\n", 26)
    write(repo / "src/plants.ts", PLANTS_TS, 26)
    git("add", "."), git("commit", "-qm", "List the plants that need water", days_ago=26)
    write(repo / "styles/plants.css", CSS, 19)
    write(repo / "index.html", '<!doctype html>\n<title>Plant tracker</title>\n<link rel="stylesheet" '
          'href="styles/plants.css">\n<main id="plants"></main>\n', 19)
    git("add", "."), git("commit", "-qm", "Add the page and its styles", days_ago=19)
    leaf_picture(repo / "images/monstera.png", (900, 640), 5, (186, 104, 72))
    git("add", "."), git("commit", "-qm", "Add a picture for the monstera", days_ago=12)
    write(repo / "docs/watering.md", "# Watering\n\n| Plant | Every |\n|---|---|\n| Monstera | 7 days |\n"
          "| Basil | 2 days |\n| Cactus | 21 days |\n", 8)
    git("add", "."), git("commit", "-qm", "Document how often to water", days_ago=8)
    git("branch", "autumn-colours")
    git("clone", "-q", "--bare", str(repo), str(remote), cwd=home)
    git("remote", "add", "origin", "../../.remotes/plant-tracker.git")
    git("fetch", "-q", "origin")
    git("branch", "-q", "--set-upstream-to=origin/main", "main")

    # The open changes: code, styles, a new picture, a new test and something to ignore.
    write(repo / "src/plants.ts", PLANTS_TS_NEW, .02)
    write(repo / "styles/plants.css", CSS.replace("border-radius: 6px", "border-radius: 12px").replace(
        "2px solid var(--soil)", "2px solid var(--leaf)") + "\n.plant .room {\n  color: var(--soil);\n}\n", .03)
    leaf_picture(repo / "images/monstera.png", (900, 640), 8, (70, 110, 160))
    write(repo / "src/plants.test.ts", 'import { overdue } from "./plants";\n\ntest("a plant watered today can wait", '
          "() => {\n  const today = new Date();\n  expect(overdue({ name: \"Basil\", room: \"Kitchen\", "
          "lastWatered: today, everyDays: 2 }, today)).toBe(-2);\n});\n", .01)
    write(repo / "debug.log", "12:01:07 loaded 3 plants\n" * 12, .01)


PLAN = """# Kitchen renovation

Everything for the new kitchen in one folder. **Start: 11 January.**

## Who does what

- [x] Measure the walls
- [x] Order the cabinets
- [ ] Choose the tiles
- [ ] Book the electrician

## Order of work

```mermaid
flowchart LR
  A[Strip old kitchen] --> B[Plumbing]
  A --> C[Electrics]
  B --> D[Tiles]
  C --> D
  D --> E[Cabinets] --> F[Cook dinner]
```

## Budget

| Item | Quote | Status |
|---|---:|:---:|
| Cabinets | 4,250 | ordered |
| Worktop | 1,180 | ordered |
| Tiles | 640 | open |
| Electrician | 875 | open |

```sh
# Total of every quote in the folder
awk -F, 'NR > 1 { sum += $3 } END { print sum }' costs.csv
```
"""
FLOORPLAN = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 420" font-family="sans-serif" font-size="16">
  <rect x="30" y="30" width="580" height="360" fill="#f4efe6" stroke="#3b3a36" stroke-width="8"/>
  <rect x="38" y="38" width="420" height="70" fill="#9db7c9"/><rect x="38" y="108" width="70" height="200" fill="#9db7c9"/>
  <rect x="140" y="50" width="80" height="46" rx="6" fill="#e9f1f5" stroke="#3b3a36"/>
  <rect x="290" y="48" width="86" height="50" fill="#3b3a36"/><circle cx="313" cy="62" r="8" fill="#e8743b"/>
  <circle cx="353" cy="62" r="8" fill="#e8743b"/><circle cx="313" cy="85" r="8" fill="#e8743b"/><circle cx="353" cy="85" r="8" fill="#e8743b"/>
  <ellipse cx="400" cy="260" rx="96" ry="58" fill="#c79a5b"/><circle cx="320" cy="200" r="20" fill="#7d5a3c"/>
  <circle cx="480" cy="200" r="20" fill="#7d5a3c"/><circle cx="320" cy="322" r="20" fill="#7d5a3c"/><circle cx="480" cy="322" r="20" fill="#7d5a3c"/>
  <path d="M610 300v80" stroke="#f4efe6" stroke-width="10"/><path d="M610 380a80 80 0 0 1-80-80" fill="none" stroke="#3b3a36" stroke-dasharray="6 6"/>
  <text x="152" y="80">Sink</text><text x="308" y="125">Hob</text><text x="374" y="266">Table</text><text x="48" y="215">Fridge</text>
</svg>
"""
RTF = r"""{\rtf1\ansi{\fonttbl{\f0 Georgia;}}{\colortbl;\red40\green90\blue140;}
{\pard\f0\fs40\cf1\b Quote 2026-118\par}
{\pard\f0\fs24 Bright Spark Electrics\line 14 Mill Street, Greenfield\par}
{\pard\f0\fs24\sa160 Dear customer, thank you for your request. We can do the work in the week of {\b 18 January}.\par}
{\trowd\cellx5200\cellx7600\pard\intbl\b Work\cell\pard\intbl\qr Price\b0\cell\row}
{\trowd\cellx5200\cellx7600\pard\intbl New circuit for the hob\cell\pard\intbl\qr 385.00\cell\row}
{\trowd\cellx5200\cellx7600\pard\intbl Six sockets above the worktop\cell\pard\intbl\qr 290.00\cell\row}
{\trowd\cellx5200\cellx7600\pard\intbl Lights under the cabinets\cell\pard\intbl\qr 200.00\cell\row}
{\pard\f0\fs24\sb200 The price includes materials and {\i a safety check} at the end.\par}}
"""


def kitchen(home):
    d = home / "Desktop" / "Kitchen renovation"
    shutil.rmtree(d, ignore_errors=True)
    write(d / "Plan.md", PLAN, 1)
    rows = [("Cabinets", "Nordline", 4250, "ordered"), ("Worktop, oak", "Nordline", 1180, "ordered"),
            ("Tiles, sage green", "Tegel & Co", 640, "open"), ("Tile adhesive", "Tegel & Co", 58, "open"),
            ("Electrician", "Bright Spark", 875, "open"), ("Plumber", "Van Dam", 720, "booked"),
            ("Sink", "Steelware", 239, "delivered"), ("Tap", "Steelware", 145, "delivered"),
            ("Induction hob", "Kestrel Home", 699, "ordered"), ("Extractor", "Kestrel Home", 420, "ordered"),
            ("Paint, 5 l", "Colour Barn", 64, "open"), ("Skip hire", "City Works", 210, "booked")]
    write(d / "costs.csv", "item,supplier,price,status\n" + "".join(
        f'"{a}",{b},{c},{s}\n' for a, b, c, s in rows), 2)
    write(d / "delivery.json", '{"order":"NL-20418","supplier":"Nordline","date":"2027-01-11","items":[{"name":"Base cabinet",'
          '"width_cm":60,"count":4},{"name":"Wall cabinet","width_cm":80,"count":3},{"name":"Oak worktop","width_cm":240,'
          '"count":1}],"lift_needed":false}\n', 3)
    write(d / "floorplan.svg", FLOORPLAN, 4)
    write(d / "quote electrician.rtf", RTF, 5)
    if (home / "Documents/garden-plot-application.pdf").exists():
        shutil.copy2(home / "Documents/garden-plot-application.pdf", d / "permit form.pdf")
    if (home / "Pictures/old-bridge.jpg").exists():
        ImageEnhance.Color(Image.open(home / "Pictures/old-bridge.jpg")).enhance(1.05).save(d / "view from window.jpg", quality=88)
    with zipfile.ZipFile(d / "tile samples.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name, colour in [("sage", (150, 170, 140)), ("sand", (214, 196, 164)), ("slate", (92, 104, 116))]:
            im = Image.new("RGB", (480, 480), (238, 236, 230))
            dr = ImageDraw.Draw(im)
            for i in range(16):
                x, y = i % 4 * 120, i // 4 * 120
                dr.rectangle([x + 4, y + 4, x + 115, y + 115], fill=tuple(c + (i * 7 % 13) - 6 for c in colour))
            tmp = d / f"{name}.png"
            im.save(tmp)
            z.write(tmp, f"tiles/{name}.png")
            tmp.unlink()
        z.writestr("tiles/prices.txt", "sage   32.00 per m2\nsand   28.50 per m2\nslate  35.00 per m2\n")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]).resolve())
