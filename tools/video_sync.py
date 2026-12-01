#!/usr/bin/env python3
"""Record assets/video/sync.{mp4,webm}, sync-poster.webp and sync.vtt: the guided Synchronize Folders flow.

Compare only; never presses Start. Same environment as scenes.py (see AGENTS.md).
"""
import subprocess
import time
from pathlib import Path

import scenes
from capture import App, env

H = scenes.H
OUT = Path(__file__).resolve().parent.parent / "assets" / "video"
RAW = Path("/dev/shm/sync-raw.mp4")


def main():
    a = App("dark").start()
    a.go(f"{H}/Photos")
    marks = []
    rec = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "15", "-video_size", "1440x900",
         "-i", env()["DISPLAY"], "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", str(RAW)],
        stdin=subprocess.PIPE)
    t0 = time.time()

    def mark(text):
        marks.append((time.time() - t0, text))

    def pause(s=2.5):
        a.move(700, 640)
        time.sleep(s)

    try:
        time.sleep(1.5)
        mark("File, Synchronize Folders opens a guided setup")
        a.click(25, 12)
        time.sleep(0.8)
        a.click(108, 415)
        time.sleep(1.5)
        a.drag(720, 52, 474, 22)
        a.drag(940, 839, 1436, 892)
        mark("Pick the two folders to compare")
        a.click(950, 402)
        a.type(f"{H}/Backup/Photos")
        a.click(700, 600)
        pause(3)
        mark("Step by step: what should the sync do?")
        scenes.sync_next(a)
        pause(2)
        a.click(700, 430)
        pause(3)
        mark("Choose the goal: copy, exact copy, or merge both ways")
        scenes.sync_next(a, 3)
        pause(2.5)
        mark("Leave out files you never want synced")
        a.click(32, 374)
        for pat in ("Thumbs.db", ".DS_Store"):
            a.type(pat)
            a.key("Return")
            a.click(32, 374)
            pause(1)
        scenes.sync_next(a, 2)
        mark("Review every change before anything is touched")
        time.sleep(3)
        a.click(1425, 495)
        pause(4)
        mark("Nothing changes until you press Start")
        time.sleep(1.5)
    finally:
        end = time.time() - t0
        rec.communicate(b"q")
        a.stop()

    vf = "scale=1280:800:flags=lanczos"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(RAW), "-vf", vf, "-c:v", "libx264", "-crf", "30",
                    "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an",
                    str(OUT / "sync.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(RAW), "-vf", vf, "-c:v", "libvpx-vp9",
                    "-crf", "38", "-b:v", "0", "-an", str(OUT / "sync.webm")], check=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(max(end - 5, 0)), "-i", str(RAW), "-vf", vf,
                    "-frames:v", "1", "-c:v", "libwebp", "-quality", "80", str(OUT / "sync-poster.webp")], check=True)

    def ts(s):
        return f"{int(s // 3600):02}:{int(s % 3600 // 60):02}:{s % 60:06.3f}"

    lines = ["WEBVTT", ""]
    for i, (t, text) in enumerate(marks):
        nxt = marks[i + 1][0] if i + 1 < len(marks) else end
        lines += [f"{ts(t)} --> {ts(nxt)}", text, ""]
    (OUT / "sync.vtt").write_text("\n".join(lines))
    RAW.unlink()


if __name__ == "__main__":
    main()
