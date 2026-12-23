#!/usr/bin/env python3
"""Cut the tour on the home page (assets/video/demo.mp4, poster.webp, demo.vtt) from the tutorial videos.

Usage: tour.py      (run it after re-recording a tutorial that is in CLIPS; needs only ffmpeg)
"""
import json
import subprocess
from pathlib import Path

VIDEO = Path(__file__).resolve().parent.parent / "assets" / "video"
SRC = VIDEO / "tutorials"
# tutorial, first step, seconds into that step, length, caption
CLIPS = [
    ("panes", 0, .3, 6.2, "Split the window into as many panes as you need."),
    ("git", 4, .2, 6.0, "Read a change side by side before you commit it."),
    ("previews", 0, .4, 5.4, "Select a file and see it: documents, tables, photos, PDFs."),
    ("logs", 1, .2, 5.6, "Filter a log and follow it live."),
    ("media", 3, .6, 6.8, "Drop a video on the player."),
]
POSTER = 9.5  # seconds into the tour


def stamp(t):
    return f"00:{int(t // 60):02d}:{t % 60:06.3f}"


args, cues, at = ["ffmpeg", "-y", "-v", "error"], ["WEBVTT", ""], 0.0
for name, step, offset, length, text in CLIPS:
    start = json.loads((SRC / f"{name}.json").read_text())["steps"][step][0] + offset
    args += ["-ss", f"{start}", "-t", f"{length}", "-i", str(SRC / f"{name}.mp4")]
    cues += [f"{stamp(at)} --> {stamp(at + length)}", text, ""]
    at += length
graph = "".join(f"[{i}:v]" for i in range(len(CLIPS))) + f"concat=n={len(CLIPS)}[v]"
subprocess.run(args + ["-filter_complex", graph, "-map", "[v]", "-an", "-c:v", "libx264", "-preset", "slow", "-crf", "24",
                       "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(VIDEO / "demo.mp4")], check=True)
subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(POSTER), "-i", str(VIDEO / "demo.mp4"), "-frames:v", "1",
                "-c:v", "libwebp", "-quality", "80", str(VIDEO / "poster.webp")], check=True)
(VIDEO / "demo.vtt").write_text("\n".join(cues))
print(f"tour: {at:.0f} s")
