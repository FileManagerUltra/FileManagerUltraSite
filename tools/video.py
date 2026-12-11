#!/usr/bin/env python3
"""Record assets/video/demo.{mp4,webm}, poster.webp and demo.vtt from the real app under Xvfb.

Usage: video.py   (same environment as scenes.py; see AGENTS.md)
Three workspaces (Code, Ops, Media) are built, then switched with Ctrl+Tab.
"""
import subprocess
import time
from pathlib import Path

import scenes
from capture import App, env

H = scenes.H
OUT = Path(__file__).resolve().parent.parent / "assets" / "video"
RAW = Path("/dev/shm/demo-raw.mp4")


def save(a, name):
    a.click(152, 12)
    a.click(190, 65)
    time.sleep(0.7)
    a.key("ctrl+a")
    a.type(name)
    a.key("Return")
    time.sleep(0.5)
    a.click(152, 12)
    a.click(180, 91)
    time.sleep(0.7)


def prepare():
    """Build the three layouts and save them as named workspaces (not recorded)."""
    a = App("dark").start()
    try:
        scenes.SCENES["terminal"](a)
        save(a, "Code")
        a.key("ctrl+t")
        time.sleep(1)
        scenes.SCENES["log"](a)
        save(a, "Ops")
        a.key("ctrl+t")
        time.sleep(1)
        scenes.SCENES["thumbs"](a)
        save(a, "Media")
    finally:
        a.stop()


def main():
    prepare()
    a = App("dark", reset=False).start()
    marks = []
    rec = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "15", "-video_size", "1440x900",
         "-i", env()["DISPLAY"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(RAW)],
        stdin=subprocess.PIPE)
    t0 = time.time()

    def mark(text):
        marks.append((time.time() - t0, text))

    def open_saved(y, text):
        mark(text)
        a.click(152, 12)
        a.click(180, 207)  # Workspace > Open saved (below Reopen Closed Workspace since 0.5.0)
        a.click(425, y)
        a.move(700, 450)
        time.sleep(3.5)

    try:
        time.sleep(1)
        open_saved(207, "Code: files, a Git-aware preview and a terminal side by side")
        open_saved(233, "Ops: a log file with level colouring and filters")
        open_saved(259, "Media: pictures as thumbnails, ready to select and compare")
        mark("Saved workspaces reopen the layout you left")
        a.click(40, 38)
        a.move(700, 450)
        time.sleep(3)
    finally:
        end = time.time() - t0
        rec.communicate(b"q")
        a.stop()

    OUT.mkdir(parents=True, exist_ok=True)
    vf = "scale=1280:800:flags=lanczos"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(RAW), "-vf", vf, "-c:v", "libx264", "-crf", "30",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
                    str(OUT / "demo.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(RAW), "-vf", vf, "-c:v", "libvpx-vp9",
                    "-crf", "38", "-b:v", "0", "-an", str(OUT / "demo.webm")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "5", "-i", str(RAW), "-vf", vf, "-frames:v", "1",
                    "-c:v", "libwebp", "-quality", "80", str(OUT / "poster.webp")], check=True)

    def ts(s):
        return f"{int(s // 3600):02}:{int(s % 3600 // 60):02}:{s % 60:06.3f}"

    lines = ["WEBVTT", ""]
    for i, (t, text) in enumerate(marks):
        nxt = marks[i + 1][0] if i + 1 < len(marks) else end
        lines += [f"{ts(t)} --> {ts(nxt)}", text, ""]
    (OUT / "demo.vtt").write_text("\n".join(lines))
    RAW.unlink()


if __name__ == "__main__":
    main()
