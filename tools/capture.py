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

HOME = Path(os.environ.get("DEMO_HOME", "/dev/shm/home"))
OUT = Path(os.environ.get("CAP_OUT") or Path(__file__).resolve().parent.parent / "assets" / "screens")
BIN = Path(os.environ.get(
    "FM_BIN", "/home/remko/code/personal/FileManagerUltra/target/agent-site/release/filemanagerultra"))
DISPLAY = os.environ.get("CAP_DISPLAY", ":97")
SIZE = (1440, 900)
DEMO_USER = os.environ.get("DEMO_USER_SO", "/tmp/demo_user.so")  # gcc -shared -fPIC -O2 -o /tmp/demo_user.so tools/demo_user.c -ldl


TMP = Path(os.environ.get("CAP_TMP", "/dev/shm"))  # raw frames and recordings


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
    if Path(DEMO_USER).exists():  # owner and group show as "demo" (see demo_user.c)
        e["LD_PRELOAD"] = " ".join(x for x in (e.get("LD_PRELOAD"), DEMO_USER) if x)
        e["DEMO_PASSWD"], e["DEMO_GROUP"] = demo_accounts()
    if extra:
        e.update(extra)
    return e


def demo_accounts():
    """Write a demo /etc/passwd and /etc/group (root, system accounts, demo = you)."""
    uid, gid = os.getuid(), os.getgid()
    d = HOME / ".run"
    d.mkdir(mode=0o700, parents=True, exist_ok=True)
    pw, gr = d / "passwd", d / "group"
    pw.write_text("root:x:0:0:root:/root:/bin/bash\n"
                  "daemon:x:1:1:daemon:/usr/sbin:/usr/sbin/nologin\n"
                  "www-data:x:33:33:www-data:/var/www:/usr/sbin/nologin\n"
                  "backup:x:34:34:backup:/var/backups:/usr/sbin/nologin\n"
                  f"demo:x:{uid}:{gid}:Demo:{HOME}:/bin/bash\n"
                  "photos:x:1002:1002:Photo library:/srv/photos:/usr/sbin/nologin\n")
    gr.write_text("root:x:0:\nadm:x:4:demo\nwww-data:x:33:\nbackup:x:34:\n"
                  f"users:x:100:demo\ndemo:x:{gid}:\nphotos:x:1002:demo\n")
    return str(pw), str(gr)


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
        self.smooth = False  # True while recording a video
        self.clicks, self.keys = [], []  # (time, x, y) and (time, combo), for the overlay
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
        self.wait_ready()
        return self

    def wait_ready(self):
        """Wait until the app answers keys: on a busy machine the first ones are lost otherwise."""
        def bar():
            with Image.open(self.raw("_ready")) as im:
                return im.convert("L").crop((10, 60, 300, 90)).tobytes()
        for _ in range(30):
            self.focus()
            before = bar()
            sh("xdotool", "key", "ctrl+l")  # opens the location editor, which looks different
            time.sleep(0.6)
            opened = bar()
            sh("xdotool", "key", "Escape")
            time.sleep(0.6)
            if max(before) > 90 and opened != before and bar() == before:
                time.sleep(0.5)
                return
        raise RuntimeError("the app does not answer keys")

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
        if self.smooth:
            self.glide(x, y)
        else:
            sh("xdotool", "mousemove", str(x), str(y))
        time.sleep(0.15)
        self.nudge()

    def glide(self, x, y):
        """Move the pointer along an eased path, so recordings show where it goes."""
        got = dict(line.split("=") for line in sh("xdotool", "getmouselocation", "--shell").stdout.split())
        x0, y0 = int(got["X"]), int(got["Y"])
        dist = ((x - x0) ** 2 + (y - y0) ** 2) ** 0.5
        steps = max(2, min(40, int(dist / 14)))
        cmd = ["xdotool"]
        for i in range(1, steps + 1):
            t = i / steps
            t = t * t * (3 - 2 * t)
            cmd += ["mousemove", str(round(x0 + (x - x0) * t)), str(round(y0 + (y - y0) * t)), "sleep", "0.012"]
        sh(*cmd)

    def click(self, x, y, button=1, double=False):
        self.move(x, y)
        time.sleep(0.35)
        self.nudge()
        time.sleep(0.2)
        for _ in range(2 if double else 1):
            self.clicks.append((time.time(), x, y))
            sh("xdotool", "mousedown", str(button))
            time.sleep(0.1)
            sh("xdotool", "mouseup", str(button))
            time.sleep(0.1)
        time.sleep(0.4)
        self.nudge()

    def key(self, *keys, wait=0.5):
        self.focus()
        for k in keys:
            self.keys.append((time.time(), k))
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
        self.clicks.append((time.time(), x1, y1))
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

    def kind(self, btn_x, name, btn_y=79):
        """Pick a pane type from the dropdown of the pane whose button is at btn_x.

        btn_x is the historical position; align with the new pane-type button.
        """
        order = ["Files", "Terminal", "Content", "SFTP", "Network", "Trash", "Media", "Git"]
        name = {"Preview": "Content"}.get(name, name)
        btn_x = {675: 653, 655: 653, 900: 895, 1389: 1367, 1380: 1367}.get(btn_x, btn_x)
        self.click(btn_x, btn_y)
        self.click(btn_x - 9, btn_y + 29 + 26 * order.index(name))
        time.sleep(0.5)

    def raw(self, name="_raw"):
        self.nudge()
        time.sleep(0.5)
        self.nudge()
        p = TMP / f"{name}.png"
        sh("ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-video_size", "1440x900",
           "-i", DISPLAY, "-frames:v", "1", str(p))
        return p

    def shot(self, name, theme, crop=None):
        """Save assets/screens/<name>-<theme>.webp (name already holds any suffix rules)."""
        p = self.raw(f"{name}-{theme}")
        if os.environ.get("PROBE"):
            dest = TMP / f"probe-{name}-{theme}.png"
            p.rename(dest)
            return dest
        dest = OUT / (f"{name}-{theme}.webp" if theme else f"{name}.webp")
        Image.open(p).convert("RGB").crop(crop or (0, 0, 1440, 900)).save(dest, "WEBP", quality=88, method=6)
        p.unlink()
        return dest
