#!/usr/bin/env python3
"""Scene scripts that produce the screenshots in assets/screens/.

Usage: scenes.py <scene> [<scene> ...] [--theme dark|light]   (default: both themes)
See capture.py for the harness and AGENTS.md for the environment.
"""
import os
import subprocess
import sys
import time
from pathlib import Path

from capture import App, HOME, TMP

H = str(HOME)
SCENES = {}


SEEDS = {}


def scene(fn):
    SCENES[fn.__name__] = fn
    return fn


def seeded(name):
    """Register a function that runs after the config reset and before the app starts."""
    def deco(fn):
        SEEDS[name] = fn
        return fn
    return deco


def seed_media(paths, index=0, position=0.0, groups=(), items=(), length=None, extra=None):
    import json
    import os
    (HOME / ".asoundrc").write_text("pcm.!default { type null }\nctl.!default { type null }\n")
    cfg = HOME / ".config" / "filemanagerultra"
    cfg.mkdir(parents=True, exist_ok=True)
    snap = {"paths": [str(p) for p in paths], "index": index, "volume": 80.0, "shuffle": False,
            "repeat": "off", "position": position, "length": length,
            "groups": list(groups), "items": list(items)}
    snap.update(extra or {})
    f = cfg / "media-queue.json"
    f.write_text(json.dumps(snap))
    os.chmod(f, 0o600)


MUSIC = HOME / "Music"
ALBUM1 = sorted((MUSIC / "Mira Okafor" / "Paper Satellites").glob("*.mp3"))
ALBUM2 = sorted((MUSIC / "Northern Lights Ensemble" / "Tidal Hours").glob("*.mp3"))
BOOK = sorted((HOME / "Audio Books" / "Tomas Lind - Wind Over Water").glob("*.mp3"))
M4B = HOME / "Audio Books" / "Elin Varga - The Lighthouse Keeper.m4b"


def queue_all():
    paths = ALBUM1 + ALBUM2 + BOOK + [M4B]
    groups = [
        {"start": 0, "len": len(ALBUM1), "name": "Paper Satellites", "dir": str(ALBUM1[0].parent)},
        {"start": len(ALBUM1), "len": len(ALBUM2), "name": "Tidal Hours", "dir": str(ALBUM2[0].parent)},
        {"start": len(ALBUM1) + len(ALBUM2), "len": len(BOOK), "name": "Tomas Lind - Wind Over Water",
         "dir": str(BOOK[0].parent)},
    ]
    return paths, groups


def three_pane(a):
    a.go(f"{H}/Downloads")
    a.key("ctrl+shift+e")
    a.click(400, 300)
    a.key("ctrl+shift+o")
    a.go(f"{H}/Documents")


@scene
def hero(a):
    three_pane(a)
    a.kind(1389, "Preview")
    a.click(330, 814)
    a.key("End")
    a.move(1300, 480)
    return "hero"


@scene
def home(a):
    """The hero of the home page: a tree and file list, pictures and a terminal."""
    a.go(H)
    a.key("ctrl+shift+e")
    a.go(f"{H}/Pictures")
    a.key("F9")
    a.key("ctrl+F3")
    a.click(1216, 79)
    a.click(1216, 79)
    a.key("ctrl+shift+o")
    a.kind(1389, "Terminal", 500)
    a.click(1100, 700)
    for cmd in ["cd ~/Projects/webshop && clear", "git status -sb", "git log --oneline"]:
        a.type(cmd)
        a.key("Return", wait=0.8)
    a.click(320, 424)  # Pictures
    a.move(560, 780)
    time.sleep(1.5)
    return "home"


@scene
def find(a):
    """Find Files with a text search: the selected file below the results."""
    a.go(H)
    a.key("ctrl+f", wait=1)
    a.type("*.ts", wait=.3)
    a.click(553, 243)
    a.type("plant", wait=.3)
    a.key("Return", wait=1.5)
    a.click(434, 416)
    a.key(*["F3"] * 6)
    a.move(200, 800)
    time.sleep(1.5)
    return "find"


def row(i):
    return 213 + 30 * i


def files_preview(a, folder, idx, nopreview=False):
    a.go(f"{H}/{folder}")
    a.key("ctrl+shift+e")
    a.click(400, 300)
    a.kind(1389, "Preview")
    a.click(330, row(idx))
    a.move(1300, 700)
    time.sleep(1.5)


@scene
def markdown(a):
    files_preview(a, "Documents", 6)
    return "markdown"


@scene
def thumbs(a):
    files_preview(a, "Pictures", 0)
    a.key("ctrl+F3")
    a.click(504, 79)
    a.click(504, 79)
    a.move(1100, 700)
    return "thumbs"


@scene
def layout(a):
    a.go(f"{H}/Pictures")
    a.key("ctrl+shift+p")
    a.click(350, 159)
    a.key("ctrl+F3")
    a.key("F9")
    a.click(345, 394)
    a.click(562, 79)
    a.click(562, 79)
    a.move(1360, 730)
    time.sleep(2)
    return "layout"


@scene
def log(a):
    files_preview(a, "Projects/api-server/logs", 0)
    return "log"


@scene
def diff(a):
    files_preview(a, "Projects/webshop/src", 2)
    a.click(1303, 118)  # Diff
    a.move(1200, 760)
    time.sleep(1.5)
    return "diff"


def git_layout(a):
    """plant-tracker in a wide Content pane, its Git pane at the right."""
    a.go(f"{H}/Projects/plant-tracker/src")
    a.key("ctrl+shift+e")
    a.kind(1389, "Git")
    a.click(750, 125)  # stay on this repository
    a.kind(675, "Content")
    a.drag(727, 600, 900, 600)


@scene
def git_pane(a):
    git_layout(a)
    a.click(1040, 321)
    a.move(1200, 640)
    time.sleep(1.5)
    return "git-pane"


@scene
def git_picture(a):
    git_layout(a)
    a.click(1040, 261)
    a.move(1200, 640)
    time.sleep(1.5)
    return "git-picture"


@scene
def console(a):
    a.go(f"{H}/Pictures")
    a.key("ctrl+shift+e")
    a.go(f"{H}/Projects/plant-tracker")
    a.key("ctrl+shift+j", wait=1)
    a.click(400, 600)
    a.click(330, row(1))
    a.key("shift+Down", "shift+Down")
    a.key("F5", wait=1.5)
    a.click(15, 790)
    a.move(700, 860)
    time.sleep(1)
    return "console"


def pick(a, i, name):
    """Home page, "Select a file": the same window each time, with another file selected."""
    a.go(f"{H}/Desktop/Kitchen renovation")
    a.key("ctrl+shift+e")
    a.kind(1389, "Content")
    a.drag(236, 600, 122, 600)  # a narrow folder tree leaves room for whole file names
    a.click(200, row(i))
    a.move(420, 760)
    time.sleep(1.5)
    return name


for _i, _n in ((4, "plan"), (0, "costs"), (3, "form"), (2, "floorplan"), (5, "quote"), (7, "photo")):
    SCENES[f"pick_{_n}"] = lambda a, i=_i, n=_n: pick(a, i, f"pick-{n}")


@scene
def terminal(a):
    a.go(f"{H}/Projects/webshop")
    a.key("ctrl+shift+e")
    a.click(400, 300)
    a.key("ctrl+shift+o")
    a.click(330, 694)  # README.md in the lower Files pane
    a.kind(1389, "Preview")
    a.click(330, 694)
    a.kind(655, "Terminal")
    a.click(330, 300)
    for cmd in ["cd ~/Projects/webshop", "git status -sb", "git log --oneline"]:
        a.type(cmd)
        a.key("Return", wait=0.8)
    a.click(330, 694)
    a.click(1304, 127)
    a.move(1300, 700)
    return "terminal"


@scene
def ai_workflow(a):
    a.go(f"{H}/Projects/webshop/src")
    a.key("ctrl+shift+e")
    a.key("ctrl+shift+e")
    a.key("ctrl+shift+b")
    a.kind(900, "Preview")
    a.kind(1380, "Terminal")
    a.click(1200, 400)
    a.type("git diff --stat")
    a.key("Return")
    a.click(300, row(2))
    a.move(700, 700)
    return "ai-workflow"


@scene
def pdf(a):
    files_preview(a, "Documents", 2)
    a.click(1371, 255)  # Fill & Sign
    time.sleep(1)
    for y, text in [(357, "Maria Jansen"), (415, "12 Orchard Lane"),
                    (473, "1234 AB Greenfield"), (531, "maria@example.com"),
                    (589, "06 1234 5678")]:
        a.click(1087, y)
        a.type(text)
    a.move(1250, 800)
    return "pdf"


@scene
def csv(a):
    files_preview(a, "Documents", 4)
    a.drag(727, 450, 330, 450)
    a.click(430, 172)
    a.type("delivered")
    a.click(1140, 249)
    a.click(1140, 249)
    a.click(900, 353)  # a row with a note, for the Record panel
    a.click(1254, 120)  # Record
    a.move(900, 700)
    return "csv"


@scene
def archive(a):
    a.go(f"{H}/Documents/archive-2025.zip")
    a.key("ctrl+shift+e")
    a.click(400, 300)
    a.kind(1389, "Preview")
    a.click(330, row(2))  # Year in review.md (an archive listing has no ".." row)
    a.move(1300, 700)
    time.sleep(1.5)
    return "archive"


@scene
def archive_changes(a):
    a.go(f"{H}/Pictures")
    a.key("ctrl+shift+e")
    a.go(f"{H}/Documents/archive-2025.zip/Photos")
    a.click(400, 300)
    a.click(330, row(4))
    a.key("shift+Down", "shift+Down")
    a.key("F5", wait=1.5)
    a.move(700, 700)
    return "archive-changes"


@scene
def editor(a):
    files_preview(a, "Projects/api-server/src", 1)
    a.key("F4", wait=1.0)
    for y in (596, 452, 284):  # fold bottom-up so the lines above do not move
        a.click(786, y)
    a.key("ctrl+f")
    a.type("Response")
    a.key("Return")
    a.move(1100, 760)
    return "editor"


@scene
def editor_live(a):
    files_preview(a, "Documents", 6)
    a.key("F4", wait=1.0)
    a.click(1100, 404)  # end of the "Vik" line
    a.key("End")
    a.key("Return")
    a.key("minus", "space", "bracketleft", "space", "bracketright", "space")
    a.type("Husavik")
    a.key("Return")
    a.key("minus", "space", "bracketleft", "space", "bracketright", "space")
    a.type("Whale-watching tour")
    a.click(1166, 120)  # Live
    time.sleep(1)
    a.key("ctrl+shift+b", wait=1)
    a.move(1000, 800)
    return "editor-live"


def start_sftp():
    """The demo SFTP server on 127.0.0.1:2222; run inside a sandbox, so it stops with the app."""
    log = open(TMP / "sftp.log", "w")
    subprocess.Popen([sys.executable, str(Path(__file__).parent / "demo_sftp_server.py"), str(TMP / "sftp-root"), "2222"],
                     stdout=log, stderr=log)
    time.sleep(2)


def seed_activity():
    start_sftp()
    roll = HOME / "Photos/Camera roll 2024"
    roll.mkdir(parents=True, exist_ok=True)
    for i in range(800):
        (roll / f"IMG_{4000 + i}.jpg").write_bytes(os.urandom(150_000 + i * 250))


for _n in ("sftp_hostkey", "sftp"):
    SEEDS[_n] = start_sftp
SEEDS["sync_activity"] = seed_activity


@scene
def network(a):
    # needs tools/demo_mdns.py running and LD_PRELOAD=/tmp/mdns_filter.so (see mdns_filter.c)
    a.go(f"{H}/Downloads")
    a.key("ctrl+shift+e")
    a.kind(1389, "Network")
    a.drag(727, 450, 380, 450)
    a.move(1000, 700)
    time.sleep(8)
    a.move(1010, 710)
    return "network"


def connect_dialog(a):
    a.go(f"{H}/Downloads")
    a.key("ctrl+shift+e")
    a.click(25, 12)
    time.sleep(0.7)
    a.click(88, 479)
    time.sleep(1.5)
    a.click(760, 268)
    a.type("127.0.0.1")
    a.click(676, 305)
    a.key("ctrl+a")
    a.type("2222")
    a.click(760, 416)
    a.type("demo")
    a.click(760, 453)
    a.type("/")
    a.move(1000, 800)


@scene
def sftp_connect(a):
    connect_dialog(a)
    return "sftp-connect"


@scene
def sftp_hostkey(a):
    connect_dialog(a)
    a.click(616, 679)
    time.sleep(3)
    a.move(1000, 800)
    return "sftp-hostkey"


@scene
def sftp(a):
    connect_dialog(a)
    a.click(616, 679)
    time.sleep(3)
    a.click(651, 573)
    time.sleep(3)
    a.click(1040, 178, double=True)
    time.sleep(2)
    a.move(1000, 800)
    return "sftp"


@seeded("media")
def _seed_media():
    paths, groups = queue_all()
    seed_media(paths, index=len(ALBUM1) + 1, position=95.0, groups=groups)


def media_layout(a):
    a.go(f"{H}/Music/Northern Lights Ensemble/Tidal Hours")
    a.key("ctrl+shift+e")
    a.key("ctrl+shift+e")
    a.key("ctrl+shift+b")
    a.kind(1389, "Media")
    a.kind(900, "Preview")
    a.click(300, row(1))


@scene
def media(a):
    media_layout(a)
    a.click(1034, 237)
    time.sleep(1.0)
    a.click(1034, 237)
    a.move(1000, 850)
    return "media"


@seeded("media_tip")
def _seed_tip():
    import os
    os.environ["PATH"] = "/tmp/stubbin:" + os.environ["PATH"]  # stub xdg-open
    paths, groups = queue_all()
    seed_media(paths, index=len(ALBUM1) + 1, groups=groups)


@scene
def media_tip(a):
    a.go(f"{H}/Music/Northern Lights Ensemble/Tidal Hours")
    a.key("ctrl+shift+e")
    a.kind(1389, "Media")
    a.click(330, row(1), double=True)
    time.sleep(2)
    a.move(1000, 600)
    return "media-tip"


VIDEOS = [HOME / "Videos" / "Fractal Zoom.mp4", HOME / "Videos" / "Colour Gradients.mp4"]


@seeded("video")
def _seed_video():
    seed_media(VIDEOS, index=0, position=7.0)


SEEDS["player_menu"] = SEEDS["subtitles"] = SEEDS["equalizer"] = SEEDS["video"]


def play_video(a):
    a.go(f"{H}/Videos")
    a.key("ctrl+shift+e")
    a.kind(1389, "Media")
    a.click(785, 237)
    time.sleep(1.5)
    a.click(785, 237)


@scene
def player_menu(a):
    play_video(a)
    a.click(1087, 300, button=3)
    time.sleep(1)
    return "player-menu"


@scene
def video(a):
    play_video(a)
    a.click(1087, 300, button=3)
    time.sleep(0.8)
    a.move(1131, 433)
    time.sleep(0.8)
    a.move(985, 433)
    time.sleep(0.4)
    a.click(950, 459)
    time.sleep(0.8)
    a.click(835, 577)  # seek to ~0:11, inside the second cue
    time.sleep(1.0)
    a.move(1000, 850)
    return "video"


@scene
def subtitles(a):
    play_video(a)
    a.click(1087, 300, button=3)
    time.sleep(0.8)
    a.click(1174, 459)
    time.sleep(1.5)
    a.move(800, 500)
    a.scroll(25)
    a.scroll(9, 4)
    a.click(895, 442)  # Yellow on black
    time.sleep(0.5)
    a.move(1000, 850)
    return "subtitles"


@scene
def equalizer(a):
    play_video(a)
    a.click(1087, 300, button=3)
    time.sleep(0.8)
    a.click(1135, 518)
    time.sleep(1.5)
    a.click(680, 346)
    time.sleep(0.8)
    a.move(672, 492)
    time.sleep(0.4)
    a.click(672, 492)
    time.sleep(0.8)
    a.move(1000, 850)
    return "equalizer"


@seeded("audiobook")
def _seed_book():
    seed_media([M4B], index=0, position=1252.0, length=2520.0)


@scene
def audiobook(a):
    a.go(f"{H}/Audio Books")
    a.key("ctrl+shift+e")
    a.kind(1389, "Media")
    a.click(935, 269)
    time.sleep(0.8)
    a.move(1250, 600)
    return "audiobook"


def sync_open(a, right="Backup/Photos"):
    """Open Synchronize Folders full-screen and fill in the two folders."""
    a.go(f"{H}/Photos")
    a.click(25, 12)
    time.sleep(0.5)
    a.click(108, 415)
    time.sleep(1.5)
    a.click(950, 422)
    a.type(right if right.startswith(("/", "sftp:")) else f"{H}/{right}")
    a.click(700, 600)  # leave the field so Next enables
    time.sleep(1.0)
    a.move(150, 800)
    time.sleep(1.0)


def sync_next(a, n=1):
    for _ in range(n):
        a.click(1050, 754)
        time.sleep(0.8)
        a.move(700, 640)
        time.sleep(0.6)


def sync_guided(a, goal=1):
    """Walk the guided steps to Review; goal 0 copy, 1 exact copy, 2 merge."""
    sync_open(a)
    sync_next(a)
    a.click(700, 290 + 82 * goal)
    sync_next(a, 3)  # goal, deleting, compare
    a.click(550, 334)
    for pat in ("Thumbs.db", ".DS_Store"):
        a.type(pat)
        a.key("Return")
        a.click(550, 334)
    sync_next(a, 2)  # leave out, keep in sync -> compare and review
    time.sleep(2.5)
    a.move(700, 700)


@scene
def sync_goal(a):
    sync_open(a)
    sync_next(a)
    a.click(700, 372)
    a.move(700, 640)
    return "sync-goal"


@scene
def sync_review(a):
    sync_guided(a, goal=1)
    return "sync-review"


def sync_advanced_open(a, goal_y=369):
    sync_open(a)
    a.click(425, 180)
    time.sleep(1)
    a.move(700, 800)
    a.click(650, 286)
    time.sleep(0.6)
    a.move(330, goal_y - 10)
    time.sleep(0.4)
    a.click(515, goal_y)
    a.click(550, 407)
    a.type("Thumbs.db, .DS_Store")
    a.click(310, 503)  # Compare
    time.sleep(3)
    a.move(700, 860)


@scene
def sync_advanced(a):
    sync_advanced_open(a)
    a.click(466, 340)  # Change settings
    a.move(600, 880)
    return "sync-advanced"


@scene
def sync_conflict(a):
    sync_advanced_open(a, goal_y=395)
    a.click(515, 408)  # Conflicts tab
    time.sleep(0.8)
    a.click(720, 501)
    time.sleep(0.8)
    a.move(1000, 520)
    return "sync-conflict"


@scene
def sync_tree(a):
    sync_advanced_open(a, goal_y=340)
    a.click(1150, 699)  # expand the list
    time.sleep(1.5)
    a.click(215, 162)  # Changes tab
    time.sleep(0.8)
    a.click(95, 241)  # fold 2026 Iceland
    time.sleep(0.6)
    a.click(720, 337)  # Old phone folder actions
    time.sleep(0.8)
    a.move(1000, 360)
    return "sync-tree"


@scene
def sync_activity(a):
    # seed_activity starts the SFTP server and adds 800 files; use a throwaway demo home
    a.go(f"{H}/Photos")
    a.click(187, 888)  # Jobs
    time.sleep(1)
    a.move(700, 500)
    sync_open(a, right="sftp://demo@127.0.0.1:2222/backups/Photos")
    sync_next(a)
    a.click(700, 290)
    sync_next(a, 4)
    a.click(447, 337)  # keep in sync
    a.move(700, 700)
    time.sleep(0.5)
    sync_next(a)
    time.sleep(2)
    a.click(760, 416)
    a.type("demo")
    a.click(616, 679)  # Connect
    time.sleep(2.5)
    a.move(700, 500)
    a.click(651, 573)  # Trust and continue
    time.sleep(4)
    a.move(700, 640)
    a.click(455, 609)
    a.key("ctrl+a")
    a.type("Photos to server")
    a.click(700, 640)
    a.click(1060, 754)
    a.click(1126, 132)
    time.sleep(0.4)
    a.move(900, 500)
    return "sync-activity"


def details_preset(a, preset, dy=0):
    a.click(1245, 79 + dy)
    a.click(510, 123 + dy, button=3)
    a.click(1395, 202 + dy)
    a.click(1300, 236 + 32 * preset + dy)
    a.click(1410, 132 + dy)


@scene
def details(a):
    a.go(f"{H}/Pictures")
    details_preset(a, 2)
    a.click(300, row(4))
    a.key("ctrl+shift+o")
    a.go(f"{H}/Music/Northern Lights Ensemble/Tidal Hours")
    details_preset(a, 3, 403)
    a.click(300, 650)
    a.move(600, 800)
    time.sleep(1)
    return "details"


@scene
def properties(a):
    # budget-2026.csv is read-only (0444) in the demo home, so Access explains a "no"
    a.go(f"{H}/Documents")
    a.click(330, row(1))
    a.key("alt+Return", wait=1.5)
    a.click(596, 163)  # Permissions tab
    time.sleep(1.2)
    a.move(1000, 820)
    return "properties"


def accent(a, x, name):
    a.go(f"{H}/Projects/api-server/src")
    a.key("ctrl+shift+e")
    a.go(H)
    a.key("ctrl+comma", wait=1.5)
    a.click(355, 270)
    a.click(x, 389)
    a.move(900, 650)
    time.sleep(0.5)
    return name


@scene
def accent_purple(a):
    return accent(a, 786, "accent-purple")


@scene
def accent_orange(a):
    return accent(a, 678, "accent-orange")


@scene
def accent_green(a):
    return accent(a, 642, "accent-green")


def run(names, themes):
    for theme in themes:
        for n in names:
            a = App(theme)
            if n in SEEDS:
                SEEDS[n]()
            a.start()
            try:
                out = SCENES[n](a)
                a.shot(out, None if n.startswith("accent") else theme)
                print("saved", out, theme)
            finally:
                a.stop()


if __name__ == "__main__":
    args = sys.argv[1:]
    themes = ["dark", "light"]
    if "--theme" in args:
        i = args.index("--theme")
        themes = [args[i + 1]]
        del args[i:i + 2]
    if any(n.startswith("accent") for n in args):
        themes = ["light"]
    run(args or list(SCENES), themes)
