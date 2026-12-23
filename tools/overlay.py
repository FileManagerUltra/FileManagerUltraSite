#!/usr/bin/env python3
"""Draw the tutorial effects on a recording: text balloons, click bursts, keycaps and camera moves.

Used by tutorials.py. composite(raw, dest, steps, clicks, keys, end, speed) reads the raw 1440x900 capture and
writes a 1280x800 intermediate. Times are seconds since the start of the recording; places are app pixels.
"""
import math
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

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
    """A comic balloon; `at` is the point its tail touches (output pixels), or None for no tail."""

    def __init__(self, text, at, side):
        f = font("AtkinsonHyperlegibleNext.woff2", 33 * SS, 800)
        lines = wrap(text, f, 430 * SS)
        tw, lh = max(f.getlength(x) for x in lines), 39 * SS
        bw, bh = int(tw + 48 * SS), int(lh * len(lines) + 30 * SS)
        pad, tail = 26 * SS, 34 * SS
        im = Image.new("RGBA", (bw + 2 * (pad + tail), bh + 2 * (pad + tail)))
        d = ImageDraw.Draw(im)
        x0, y0 = pad + tail, pad + tail
        w, h = bw / SS, bh / SS
        if at is None:
            cx, cy = OW / 2, OH - 40 - h / 2
        else:
            ax, ay = at
            side = side or ("right" if ax < OW * .5 else "left")
            gap = 42
            cx, cy = {"right": (ax + gap + w / 2, ay), "left": (ax - gap - w / 2, ay),
                      "below": (ax, ay + gap + h / 2), "above": (ax, ay - gap - h / 2)}[side]
            cx = min(max(cx, w / 2 + 14), OW - w / 2 - 14)
            cy = min(max(cy, h / 2 + 14), OH - h / 2 - 14)
            # Tail: a wedge from the edge nearest the target to the target itself.
            tx, ty = x0 + bw / 2 + (ax - cx) * SS, y0 + bh / 2 + (ay - cy) * SS
            k = 15 * SS
            if side in ("right", "left"):
                ex = x0 + 6 if side == "right" else x0 + bw - 6
                tip = ex + (-tail if side == "right" else tail)
                my = min(max(ty, y0 + k + 8), y0 + bh - k - 8)
                poly = [(ex, my - k), (tip, my + (ty - my) * .5), (ex, my + k)]
            else:
                ey = y0 + 6 if side == "below" else y0 + bh - 6
                tip = ey + (-tail if side == "below" else tail)
                mx = min(max(tx, x0 + k + 8), x0 + bw - k - 8)
                poly = [(mx - k, ey), (mx + (tx - mx) * .5, tip), (mx + k, ey)]
        # Comic lettering: a hard orange shadow, an ink outline, then the paper.
        for o, grow, c in ((8 * SS, 4 * SS, ORANGE), (0, 4 * SS, INK), (0, 0, BONE)):
            box = [x0 + o - grow, y0 + o - grow, x0 + bw + o + grow, y0 + bh + o + grow]
            d.rounded_rectangle(box, 13 * SS + grow, fill=(*c, 255))
            if at is not None:
                pts = [(px + o, py + o) for px, py in poly]
                d.polygon(pts, fill=(*c, 255))
                if grow:
                    d.line([*pts, pts[0]], fill=(*c, 255), width=2 * grow, joint="curve")
        for i, line in enumerate(lines):
            d.text((x0 + 24 * SS, y0 + 11 * SS + i * lh), line, font=f, fill=INK)
        self.im, self.cx, self.cy = im, cx, cy

    def draw(self, frame, t, life):
        s = pop(t) * (1 - ease((t - life + .16) / .16))
        paste(frame, self.im, self.cx, self.cy, s)


def keycaps(combo):
    names = {"ctrl": "Ctrl", "shift": "Shift", "alt": "Alt", "Return": "Enter", "Escape": "Esc", "bracketleft": "[",
             "equal": "+", "minus": "-", "comma": ",", "Delete": "Del", "BackSpace": "Backspace",
             "Down": "\u2193", "Up": "\u2191"}
    f = font("AtkinsonHyperlegibleMono.woff2", 40 * SS, 700)
    caps = [names.get(k, k.upper() if len(k) == 1 else k) for k in combo.split("+")]
    widths = [int(max(f.getlength(c) + 44 * SS, 74 * SS)) for c in caps]
    gap, h = 12 * SS, 74 * SS
    im = Image.new("RGBA", (sum(widths) + gap * (len(caps) - 1) + 20 * SS, h + 26 * SS))
    d = ImageDraw.Draw(im)
    x, y = 10 * SS, 8 * SS
    for c, w in zip(caps, widths):
        d.rounded_rectangle([x, y + 9 * SS, x + w, y + h + 9 * SS], 13 * SS, fill=(*ORANGE, 255))
        d.rounded_rectangle([x, y, x + w, y + h], 13 * SS, fill=(*BONE, 255))
        d.text((x + w / 2, y + h / 2), c, font=f, fill=INK, anchor="mm")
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


def composite(raw, dest, steps, clicks, keys, end, speed=1.0):
    """steps: [{t, balloon, at, side, zoom}]; clicks: [(t, x, y)]; keys: [(t, combo)]."""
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

    balloons = []
    for i, s in enumerate(steps):
        stop = steps[i + 1]["t"] if i + 1 < len(steps) else end
        x, y, w, h = camera(s["t"] + 1)
        at = s["at"] and ((s["at"][0] - x) * OW / w, (s["at"][1] - y) * OH / h)
        balloons.append((s["t"] + .12, stop, Balloon(s["balloon"], at, s["side"])))
    caps = [(t, keycaps(c)) for t, c in keys]
    src = subprocess.Popen(["ffmpeg", "-loglevel", "error", "-i", str(raw), "-vf", f"setpts=PTS/{speed}", "-r",
                            str(FPS), "-f", "rawvideo", "-pix_fmt",
                            "rgb24", "-"], stdout=subprocess.PIPE)
    out = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s",
                            f"{OW}x{OH}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "10",
                            str(dest)], stdin=subprocess.PIPE)
    n = 0
    while len(buf := src.stdout.read(W * H * 3)) == W * H * 3:
        t = n / FPS
        n += 1
        x, y, w, h = camera(t)
        im = Image.frombuffer("RGB", (W, H), buf, "raw", "RGB", 0, 1).resize(
            (OW, OH), Image.BICUBIC, box=(x, y, x + w, y + h))
        for ct, cx, cy in clicks:
            if 0 <= t - ct < .6:
                burst(im, (cx - x) * OW / w, (cy - y) * OH / h, t - ct)
        for start, stop, b in balloons:
            if start <= t < stop:
                b.draw(im, t - start, stop - start)
        now = [(t - kt, c) for kt, c in caps if 0 <= t - kt < 1.25]
        if now:
            age, c = min(now, key=lambda k: k[0])
            low = any(a <= t < z and b.cy > OH * .7 for a, z, b in balloons)  # never cover a balloon
            paste(im, c, OW / 2, 90 if low else OH - 74, pop(age) * (1 - ease((age - 1.1) / .15)))
        out.stdin.write(im.tobytes())
    out.stdin.close()
    if src.wait() or out.wait():
        raise SystemExit("overlay: ffmpeg failed")
