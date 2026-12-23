#!/usr/bin/env python3
"""Draw the tutorial effects on a recording: text balloons, click bursts, keycaps and camera moves.

Used by tutorials.py. composite(raw, dest, steps, clicks, keys, end, speed) reads the raw 1440x900 capture and
writes a 1280x800 intermediate. Times are seconds since the start of the recording; places are app pixels.
"""
import math
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONTS = Path(__file__).resolve().parent.parent / "assets" / "fonts"
W, H, OW, OH, FPS = 1440, 900, 1280, 800, 30
ORANGE, INK, BONE = (255, 77, 31), (11, 12, 17), (244, 241, 234)
SS = 2  # sprites are drawn at twice the size for smooth edges


def font(name, size, weight):
    f = ImageFont.truetype(str(FONTS / name), size)
    f.set_variation_by_axes([weight])
    return f


def wrap(text, f, width):
    lines, line = [], ""
    for word in text.split():
        t = f"{line} {word}".strip()
        if line and f.getlength(t) > width:
            lines.append(line)
            line = word
        else:
            line = t
    return [*lines, line]


class Balloon:
    """A comic balloon. `at` is what it points to (output pixels) or None; place() decides where it goes."""

    def __init__(self, text, at):
        self.font = font("AtkinsonHyperlegibleNext.woff2", 33 * SS, 800)
        self.lines, self.at = wrap(text, self.font, 430 * SS), at
        self.w = max(self.font.getlength(x) for x in self.lines) / SS + 48
        self.h = 39 * len(self.lines) + 30

    def place(self, cx, cy):
        self.cx, self.cy = cx, cy
        far = max(abs(self.at[0] - cx) - self.w / 2, abs(self.at[1] - cy) - self.h / 2) if self.at else 0
        reach = int(max(far, 0)) + 30  # room for the tail around the balloon
        bw, bh = int(self.w * SS), int(self.h * SS)
        im = Image.new("RGBA", (bw + 2 * reach * SS, bh + 2 * reach * SS))
        d = ImageDraw.Draw(im)
        x0 = y0 = reach * SS
        poly = None
        if self.at:
            # Tail: a wedge from the edge of the balloon all the way to the target, however far that is.
            tx, ty = self.at[0] - cx, self.at[1] - cy
            ex, ey = (min(max(v, 24 - m), m - 24) for v, m in ((tx, self.w / 2), (ty, self.h / 2)))
            if abs(tx) - self.w / 2 > abs(ty) - self.h / 2:
                ex = math.copysign(self.w / 2 - 12, tx)
            else:
                ey = math.copysign(self.h / 2 - 12, ty)
            gap = math.hypot(tx - ex, ty - ey)
            half = 15 - 7 * ease((gap - 60) / 200)  # the longer, the slimmer: it may cross something
            side = -(ty - ey) / max(gap, 1) * half, (tx - ex) / max(gap, 1) * half  # square to the tail
            k = max(gap - 20, 0) / max(gap, 1)
            tip = ex + (tx - ex) * k, ey + (ty - ey) * k
            poly = [(x0 + bw / 2 + px * SS, y0 + bh / 2 + py * SS)
                    for px, py in ((ex - side[0], ey - side[1]), tip, (ex + side[0], ey + side[1]))]
        # Comic lettering: a hard orange shadow, an ink outline, then the paper.
        for o, grow, c in ((8 * SS, 4 * SS, ORANGE), (0, 4 * SS, INK), (0, 0, BONE)):
            box = [x0 + o - grow, y0 + o - grow, x0 + bw + o + grow, y0 + bh + o + grow]
            d.rounded_rectangle(box, 13 * SS + grow, fill=(*c, 255))
            if poly:
                pts = [(px + o, py + o) for px, py in poly]
                d.polygon(pts, fill=(*c, 255))
                if grow:
                    d.line([*pts, pts[0]], fill=(*c, 255), width=2 * grow, joint="curve")
        for i, line in enumerate(self.lines):
            d.text((x0 + 24 * SS, y0 + (11 + i * 39) * SS), line, font=self.font, fill=INK)
        self.im = im

    def draw(self, frame, t, life):
        s = pop(t) * (1 - ease((t - life + .16) / .16))
        paste(frame, self.im, self.cx, self.cy, s)


def keycaps(combo):
    names = {"ctrl": "Ctrl", "shift": "Shift", "alt": "Alt", "Return": "Enter", "Escape": "Esc", "bracketleft": "[",
             "equal": "+", "minus": "-", "comma": ",", "Delete": "Del", "BackSpace": "Backspace",
             "Down": "", "Up": ""}  # the font has no arrows: drawn below
    f = font("AtkinsonHyperlegibleMono.woff2", 40 * SS, 700)
    caps = [names.get(k, k.upper() if len(k) == 1 else k) for k in combo.split("+")]
    widths = [int(max(f.getlength(c) + 44 * SS, 74 * SS)) for c in caps]
    gap, h = 12 * SS, 74 * SS
    im = Image.new("RGBA", (sum(widths) + gap * (len(caps) - 1) + 20 * SS, h + 26 * SS))
    d = ImageDraw.Draw(im)
    x, y = 10 * SS, 8 * SS
    for key, c, w in zip(combo.split("+"), caps, widths):
        d.rounded_rectangle([x, y + 9 * SS, x + w, y + h + 9 * SS], 13 * SS, fill=(*ORANGE, 255))
        d.rounded_rectangle([x, y, x + w, y + h], 13 * SS, fill=(*BONE, 255))
        d.text((x + w / 2, y + h / 2), c, font=f, fill=INK, anchor="mm")
        if key in ("Down", "Up"):
            mx, my, q = x + w / 2, y + h / 2, SS * (1 if key == "Down" else -1)
            d.line([mx, my - 15 * q, mx, my + 6 * q], fill=INK, width=6 * SS)
            d.polygon([(mx - 13 * q, my + 2 * q), (mx + 13 * q, my + 2 * q), (mx, my + 17 * q)], fill=INK)
        x += w + gap
    return im


def ease(t):
    t = min(max(t, 0), 1)
    return t * t * (3 - 2 * t)


def pop(t):
    """Scale of something popping in: overshoots, then settles."""
    if t <= 0:
        return 0
    if t < .15:
        return .4 + .68 * ease(t / .15)
    return 1.08 - .08 * ease((t - .15) / .12)


def paste(frame, sprite, cx, cy, scale):
    if scale <= .05:
        return
    w, h = int(sprite.width * scale / SS), int(sprite.height * scale / SS)
    im = sprite.resize((w, h), Image.BILINEAR)
    frame.paste(im, (int(cx - w / 2), int(cy - h / 2)), im)


def burst(frame, x, y, t):
    """A click: a comic starburst that snaps open, then flies apart as sparks."""
    r = 78
    im = Image.new("RGBA", (r * 2 * SS, r * 2 * SS))
    d = ImageDraw.Draw(im)
    c = r * SS
    fade = int(255 * (1 - ease((t - .18) / .2)))
    if fade > 0:
        size = pop(t * 1.6)
        for k, colour in ((1, INK), (.86, ORANGE), (.4, BONE)):
            pts = []
            for i in range(20):
                q = (38 if i % 2 else (58 if i % 4 else 66)) * k * size * SS
                a = i * math.pi / 10 + .2
                pts.append((c + q * math.cos(a), c + q * math.sin(a)))
            hole = 0 if colour == BONE else fade
            d.polygon(pts, fill=(*colour, hole))
        q = 17 * SS * size  # keep what was clicked visible in the middle
        d.ellipse([c - q, c - q, c + q, c + q], fill=(0, 0, 0, 0))
    p = (t - .12) / .42
    if 0 < p < 1:
        near, far = (34 + 34 * ease(p)) * SS, (46 + 30 * (1 - (1 - p) ** 3)) * SS
        for i in range(10):
            a = i * math.pi / 5 + .36
            d.line([c + near * math.cos(a), c + near * math.sin(a), c + far * math.cos(a), c + far * math.sin(a)],
                   fill=(*BONE, int(255 * (1 - p))), width=5 * SS)
    paste(frame, im, x, y, 1)


CELL = 8  # the grid on which places are compared, in pixels


def footage(raw, speed, fps=5):
    """The recording in small: grey frames at a quarter of the size."""
    w, h = W // 4, H // 4
    out = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(raw), "-vf",
                          f"setpts=PTS/{speed},fps={fps},scale={w}:{h}:flags=area,format=gray", "-f", "rawvideo", "-"],
                         stdout=subprocess.PIPE, check=True).stdout
    return np.frombuffer(out, np.uint8).reshape(-1, h, w).astype(np.int16), fps


def importance(film, fps, start, stop, view, points):
    """What a balloon must not cover during a step, per CELL of the output: 0 is empty, high is what it is about.

    Returned twice: without and with the places that are clicked or pointed at."""
    part = film[int(start * fps):max(int(stop * fps), int(start * fps) + 2)]
    # What changes during the step is what the step shows; text and pictures matter less.
    changed = (np.abs(part - part[0]) > 14).max(0)
    detail = np.zeros_like(changed)
    for f in part[::3]:
        detail[:, 1:] |= np.abs(np.diff(f, axis=1)) > 12
        detail[1:] |= np.abs(np.diff(f, axis=0)) > 12
    changed, detail = (np.asarray(Image.fromarray(m).filter(ImageFilter.MaxFilter(5))) for m in
                       (changed.astype(np.uint8), detail.astype(np.uint8)))  # the space between letters counts too
    news = changed * detail  # background that changed colour is not worth much
    x, y, w, h = (v / 4 for v in view)
    size = (OW // CELL, OH // CELL)
    grid = sum(weight * np.asarray(Image.fromarray(m * 255).resize(size, Image.BOX, box=(x, y, x + w, y + h)),
                                   np.float32) / 255 for m, weight in ((news, 2), (changed, .3), (detail, 1)))
    gy, gx = np.mgrid[0:size[1], 0:size[0]] * CELL + CELL / 2
    kept = grid + sum(6 * (np.hypot(gx - px, gy - py) < 44) for px, py in points)
    return grid, kept


def best_place(grid, w, h, cost):
    """Centre of the w x h box that covers least; cost(x, y) adds a preference for places."""
    total = np.pad(grid, ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    cw, ch = math.ceil((w + 24) / CELL), math.ceil((h + 24) / CELL)  # with a margin, and room for the shadow
    covered = (total[ch:, cw:] - total[:-ch, cw:] - total[ch:, :-cw] + total[:-ch, :-cw]) / (cw * ch)
    gy, gx = np.mgrid[0:covered.shape[0], 0:covered.shape[1]]
    x, y = (gx + cw / 2) * CELL, (gy + ch / 2) * CELL
    score = 1.5 * covered + cost(x, y)
    k = np.unravel_index(score.argmin(), score.shape)
    return float(x[k]), float(y[k]), float(covered[k])


def cover(grid, x, y, w, h):
    """Mark a place as taken."""
    a, b = (max(int(v / CELL), 0) for v in (y - h / 2, x - w / 2))
    grid[a:math.ceil((y + h / 2) / CELL), b:math.ceil((x + w / 2) / CELL)] += 20


def composite(raw, dest, steps, clicks, keys, end, speed=1.0, stills=None):
    """steps: [{t, balloon, at, zoom}]; clicks: [(t, x, y)]; keys: [(t, combo)].

    stills: write only one PNG per step, as <stills>-NN.png, and no video."""
    # Camera: (time, centre x, centre y, zoom) targets, eased over .55 s.
    cams = [(s["t"], *(s["zoom"] or (W / 2, H / 2, 1))) for s in steps]

    def camera(t):
        cur = (W / 2, H / 2, 1)
        for ct, x, y, z in cams:
            if t < ct:
                break
            k = ease((t - ct) / .55)
            cur = tuple(a + (b - a) * k for a, b in zip(cur, (x, y, z)))
        x, y, z = cur
        w, h = W / z, H / z
        return min(max(x - w / 2, 0), W - w), min(max(y - h / 2, 0), H - h), w, h

    film, fps = footage(raw, speed)
    balloons, caps = [], []
    for i, s in enumerate(steps):
        stop = steps[i + 1]["t"] if i + 1 < len(steps) else end
        x, y, w, h = camera(s["t"] + 1)

        def seen(px, py):
            return (px - x) * OW / w, (py - y) * OH / h
        at = s["at"] and seen(*s["at"])
        points = [seen(cx, cy) for t, cx, cy in clicks if s["t"] <= t < stop] + [at] * bool(at)
        under, grid = importance(film, fps, s["t"], stop, (x, y, w, h), points)
        b = Balloon(s["balloon"], at)

        def far(px, py):
            """Close to what it points to, but not on top of it."""
            if not at:
                return np.abs(py - OH * .8) / 2000 + np.abs(px - OW / 2) / 4000
            gap = np.hypot(np.maximum(np.abs(px - at[0]) - b.w / 2, 0), np.maximum(np.abs(py - at[1]) - b.h / 2, 0))
            # The tail may cross things, but rather not what the step is about.
            crossed = 0
            for k in (.2, .4, .6, .8):
                ex, ey = (np.clip(a, c - m / 2, c + m / 2) for a, c, m in ((at[0], px, b.w), (at[1], py, b.h)))
                qx, qy = ex + (at[0] - ex) * k, ey + (at[1] - ey) * k
                crossed = crossed + under[np.clip(qy / CELL, 0, OH // CELL - 1).astype(int),
                                          np.clip(qx / CELL, 0, OW // CELL - 1).astype(int)] / 4
            return (np.maximum(gap - 60, 0) / 900 + np.maximum(gap - 300, 0) / 120 + (gap < 30)
                    + crossed * np.clip(gap / 700, 0, .4))
        bx, by, covered = best_place(grid, b.w, b.h, far)
        b.place(bx, by)
        print(f"  {s['t']:5.1f} {s['balloon']:32} at {bx:4.0f},{by:3.0f}  covers {covered:.2f}")
        balloons.append((s["t"] + .12, stop, b))
        cover(grid, bx, by, b.w + 40, b.h + 40)
        if at:
            for k in range(20):  # the tail
                cover(grid, bx + (at[0] - bx) * k / 20, by + (at[1] - by) * k / 20, 40, 40)
        # The key caps of a step all appear in one place, by preference low in the middle.
        mine = [(t, keycaps(c)) for t, c in keys if s["t"] <= t < stop]
        if mine:
            kw, kh = (max(im.size[d] for _, im in mine) / SS for d in (0, 1))
            kx, ky, _ = best_place(grid, kw, kh, lambda px, py: np.abs(px - OW / 2) / 2500 + np.abs(py - OH + 74) / 2500)
            caps += [(t, im, kx, ky) for t, im in mine]
    src = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(raw), "-vf", f"setpts=PTS/{speed}", "-r",
                            str(FPS), "-f", "rawvideo", "-pix_fmt",
                            "rgb24", "-"], stdout=subprocess.PIPE)
    wanted = {int((b[0] + (b[1] - b[0]) * .72) * FPS): f"{stills}-{i:02d}.png" for i, b in enumerate(balloons, 1)}
    out = None if stills else subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                            str(dest)], stdin=subprocess.PIPE)
    n = 0
    while len(buf := src.stdout.read(W * H * 3)) == W * H * 3:
        t = n / FPS
        n += 1
        if stills and n - 1 not in wanted:
            continue
        x, y, w, h = camera(t)
        im = Image.frombuffer("RGB", (W, H), buf, "raw", "RGB", 0, 1).resize(
            (OW, OH), Image.BICUBIC, box=(x, y, x + w, y + h))
        for ct, cx, cy in clicks:
            if 0 <= t - ct < .6:
                burst(im, (cx - x) * OW / w, (cy - y) * OH / h, t - ct)
        for start, stop, b in balloons:
            if start <= t < stop:
                b.draw(im, t - start, stop - start)
        now = [(t - kt, *c) for kt, *c in caps if 0 <= t - kt < 1.25]
        if now:
            age, c, kx, ky = min(now, key=lambda k: k[0])
            paste(im, c, kx, ky, pop(age) * (1 - ease((age - 1.1) / .15)))
        if stills:
            im.save(wanted[n - 1])
        else:
            out.stdin.write(im.tobytes())
    if stills:
        return
    out.stdin.close()
    if src.wait() or out.wait():
        raise SystemExit("overlay: ffmpeg failed")
