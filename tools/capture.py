#!/usr/bin/env python3
"""Helpers for capturing site screenshots from the real app under Xvfb.

Import this from a scene script:  from capture import App
Needs Xvfb, xdotool and ffmpeg on PATH (see AGENTS.md), Pillow, and a demo home
made by tools/make_demo_data.py at /dev/shm/home.
"""
import os
import shutil
import subprocess
import time
from pathlib import Path

from PIL import Image

HOME = Path("/dev/shm/home")
OUT = Path(__file__).resolve().parent.parent / "assets" / "screens"
BIN = Path(os.environ.get(
    "FM_BIN", "/home/remko/code/FileManagerUltra/target/agent-site/release/filemanagerultra"))
DISPLAY = os.environ.get("CAP_DISPLAY", ":97")
SIZE = (1440, 900)


def sh(*cmd, **kw):
    kw.setdefault("check", False)
    return subprocess.run(cmd, env=env(), capture_output=True, text=True, **kw)


def env(extra=None):
    e = dict(os.environ)
    e.update(DISPLAY=DISPLAY, HOME=str(HOME), USER="demo", LOGNAME="demo",
             XDG_CONFIG_HOME=str(HOME / ".config"), XDG_DATA_HOME=str(HOME / ".local/share"),
             XDG_CACHE_HOME=str(HOME / ".cache"), XDG_STATE_HOME=str(HOME / ".local/state"),
             XDG_RUNTIME_DIR=str(HOME / ".run"))
    e.pop("WAYLAND_DISPLAY", None)
    e["WINIT_UNIX_BACKEND"] = "x11"
    if extra:
        e.update(extra)
    return e


def write_prefs(theme="dark", extra=""):
    cfg = HOME / ".config" / "filemanagerultra"
    cfg.mkdir(parents=True, exist_ok=True)
    (HOME / ".run").mkdir(mode=0o700, exist_ok=True)
    (cfg / "prefs.toml").write_text(
        f'theme = "{theme}"\ncheck_updates = false\n{extra}\n'
        "[window_geometry]\nsize = [1440.0, 900.0]\n")


class App:
    def __init__(self, theme="dark", extra_prefs="", reset=True, args=()):
        if reset:
            shutil.rmtree(HOME / ".config" / "filemanagerultra", ignore_errors=True)
            shutil.rmtree(HOME / ".local/share/filemanagerultra", ignore_errors=True)
        write_prefs(theme, extra_prefs)
        self.args = list(args)
        self.proc = None

    def start(self):
        before = set(sh("xdotool", "search", "--name", "").stdout.split())
        self.proc = subprocess.Popen([str(BIN), *self.args], env=env(), stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL, cwd=str(HOME))
        for _ in range(60):
            time.sleep(0.5)
            w = [x for x in sh("xdotool", "search", "--name", "").stdout.split() if x not in before]
            if w:
                self.win = w[-1]
                break
        else:
            raise RuntimeError("no window")
        sh("xdotool", "windowmove", self.win, "0", "0")
        time.sleep(2)
        self.focus()
        return self

    def stop(self):
        if self.proc:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()

    def focus(self):
        sh("xdotool", "windowfocus", "--sync", self.win)

    def nudge(self):
        sh("xdotool", "mousemove_relative", "--", "1", "0")
        sh("xdotool", "mousemove_relative", "--", "-1", "0")

    def move(self, x, y):
        sh("xdotool", "mousemove", str(x), str(y))
        time.sleep(0.15)
        self.nudge()

    def click(self, x, y, button=1, double=False):
        self.move(x, y)
        time.sleep(0.35)
        self.nudge()
        time.sleep(0.2)
        for _ in range(2 if double else 1):
            sh("xdotool", "mousedown", str(button))
            time.sleep(0.1)
            sh("xdotool", "mouseup", str(button))
            time.sleep(0.1)
        time.sleep(0.4)
        self.nudge()

    def key(self, *keys, wait=0.5):
        self.focus()
        for k in keys:
            sh("xdotool", "key", "--delay", "60", k)
            time.sleep(0.12)
        time.sleep(wait)
        self.nudge()

    def type(self, text, wait=0.4):
        self.focus()
        sh("xdotool", "type", "--delay", "45", text)
        time.sleep(wait)
        self.nudge()

    def scroll(self, clicks, button=5):
        """Wheel at the current pointer position; button 5 scrolls down, 4 up."""
        for _ in range(clicks):
            sh("xdotool", "click", str(button))
            time.sleep(0.08)
        time.sleep(0.3)
        self.nudge()

    def drag(self, x1, y1, x2, y2):
        self.move(x1, y1)
        time.sleep(0.4)
        self.nudge()
        time.sleep(0.2)
        sh("xdotool", "mousedown", "1")
        time.sleep(0.2)
        for i in range(1, 16):
            sh("xdotool", "mousemove", str(x1 + (x2 - x1) * i // 15), str(y1 + (y2 - y1) * i // 15))
            time.sleep(0.05)
        time.sleep(0.2)
        sh("xdotool", "mouseup", "1")
        time.sleep(0.4)
        self.nudge()

    def go(self, path):
        self.key("ctrl+l")
        self.key("ctrl+a")
        self.type(path)
        self.key("Return", wait=0.8)

    def kind(self, btn_x, name, btn_y=74):
        """Pick a pane type from the dropdown of the pane whose button is at btn_x."""
        order = ["Files", "Terminal", "Preview", "SFTP", "Network", "Trash", "Media"]
        self.click(btn_x, btn_y)
        self.click(btn_x - 9, btn_y + 29 + 26 * order.index(name))
        time.sleep(0.5)

    def raw(self, name="_raw"):
        self.nudge()
        time.sleep(0.5)
        self.nudge()
        p = Path(f"/dev/shm/{name}.png")
        sh("ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", "1440x900",
           "-i", DISPLAY, "-frames:v", "1", str(p))
        return p

    def shot(self, name, theme):
        """Save assets/screens/<name>-<theme>.webp (name already holds any suffix rules)."""
        p = self.raw(f"{name}-{theme}")
        if os.environ.get("PROBE"):
            dest = Path(f"/dev/shm/probe-{name}-{theme}.png")
            p.rename(dest)
            return dest
        dest = OUT / (f"{name}-{theme}.webp" if theme else f"{name}.webp")
        Image.open(p).convert("RGB").save(dest, "WEBP", quality=88, method=6)
        p.unlink()
        return dest
