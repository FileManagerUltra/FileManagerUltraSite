#!/usr/bin/env python3
"""Record the tutorial videos in assets/video/tutorials/ from the real app under Xvfb.

Usage: tutorials.py <name> [<name> ...]      records <name>.mp4, .webp (poster), .vtt and .json (steps)
       PROBE=1 tutorials.py <name>           no video: one PNG at the end of every step, to check a script
       KEEP=1 tutorials.py <name>            only record, and keep the take; then
       REDRAW=1 tutorials.py <name>          draw the film from that take, as often as you like
                                             (with PROBE=1 as well: one still per step, in seconds)

Each tutorial is a generator: everything before the first yield is preparation and is not recorded;
every `yield "text"` starts a step, whose text becomes the caption and the clickable step on the page.
Same environment as scenes.py (see AGENTS.md, "Tutorial videos").
"""
import json
import os
import subprocess
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

import overlay
import scenes
from capture import HOME, TMP, App, env

H = str(HOME)
OUT = Path(os.environ.get("CAP_VIDEO") or Path(__file__).resolve().parent.parent / "assets" / "video" / "tutorials")
PROBE, KEEP, REDRAW = (bool(os.environ.get(k)) for k in ("PROBE", "KEEP", "REDRAW"))
TUTORIALS, POSTER, SEEDS = {}, {}, {}


def tutorial(poster, seed=None):
    """poster: the step (counted from 1) whose last frame is the poster."""
    def deco(fn):
        name = fn.__name__.strip("_")
        TUTORIALS[name], POSTER[name], SEEDS[name] = fn, poster, seed
        return fn
    return deco


def row(i):
    return 208 + 30 * i


def say(balloon, step, at=None, zoom=None):
    """One step. balloon: the few words in the video; step: the sentence on the page and in the captions.

    at: what the balloon points to (the first click of the step if left out, nothing if False), zoom: (x, y, factor) to move the
    camera there during the step. overlay.py finds the place for the balloon: near `at`, off whatever matters.
    """
    return {"balloon": balloon, "text": step, "at": at, "zoom": zoom}


def rest(s=1.6):
    time.sleep(s)


def split(a, folder, right=None):
    """Two equal panes: a folder on the left and a second pane of the given kind on the right."""
    a.go(f"{H}/{folder}")
    a.key("ctrl+shift+e")
    if right:
        a.kind(1389, right)


# --- Tutorials -------------------------------------------------------------------------------

@tutorial(poster=3)
def panes(a):
    a.go(f"{H}/Documents")
    a.move(700, 600)
    yield say("Split the window", "Ctrl+Shift+E splits a pane to the right. The new pane has its own folder, history and "
              "selection.", at=(1080, 74))
    a.key("ctrl+shift+e")
    a.go(f"{H}/Pictures")
    yield say("Split again, downwards", "Ctrl+Shift+O splits a pane down. Split as often as you like.", at=(1080, 498))
    a.key("ctrl+shift+o")
    a.go(f"{H}/Projects/webshop")
    yield say("Press T for a terminal", "Ctrl+Shift+Tab opens the Switcher. Press the letter of the pane you want: T for a "
              "terminal, G for Git, M for Media.", at=(455, 381))
    a.key("ctrl+shift+Tab")
    rest(1.6)
    a.key("t")
    rest(1)
    a.type("git log --oneline")
    a.key("Return")
    yield say("Drag to resize", "Drag the line between two panes to give one of them more room.", at=(520, 640))
    a.drag(727, 640, 520, 640)
    rest(.5)
    yield say("One pane, full size", "Ctrl+Shift+X shows one pane alone. Press it again and the others come back.",
              at=(1384, 74))
    a.click(330, 700)
    a.key("ctrl+shift+x")
    rest(1.2)
    a.key("ctrl+shift+x")
    rest(.6)
    yield say("A fresh workspace", "Ctrl+T opens a workspace tab with its own panes, for another job.", at=(230, 38))
    a.key("ctrl+t")
    a.go(f"{H}/Music")
    rest(.4)
    yield say("And back again", "Ctrl+Tab returns to the workspace you came from. Workspace, Save Workspace keeps a "
              "layout for later.", at=(70, 38))
    a.key("ctrl+Tab")
    rest(1.6)


@tutorial(poster=4)
def files(a):
    split(a, "Downloads")
    a.go(f"{H}/Documents")
    a.click(1200, 800)
    yield say("From here...", "Two folders side by side: Downloads on the left, Documents on the right.", at=(330, 74))
    rest(.4)
    yield say("...to a new folder", "F7 makes a new folder in the pane you are in. Double-click it to open it.",
              at=(1040, 208))
    a.key("F7", wait=.5)
    a.type("Installers", wait=.3)
    a.key("Return", wait=.8)
    a.click(1040, row(0), double=True)
    rest(.5)
    yield say("Hold Shift to select a range", "Click the first file, then hold Shift for a range, or Ctrl to pick files "
              "one by one.", at=(330, row(5)))
    a.click(330, row(2))
    a.key("shift+Down", "shift+Down", "shift+Down")
    rest(.4)
    yield say("F5 copies them across", "F5 copies the selection to the other pane. F6 moves it.", at=(1040, row(3)))
    a.key("F5", wait=.8)
    a.move(1200, 760)
    rest(1)
    yield say("F2 renames", "F2 changes a name.", at=(1040, row(1)))
    a.click(1040, row(1))
    a.key("F2", wait=.6)
    a.key("ctrl+a")
    a.type("old printer driver.deb", wait=.4)
    a.key("Return", wait=.8)
    yield say("F8 throws away", "F8 or Delete moves files to the trash, not off the disk.", at=(1040, row(2)))
    a.click(1040, row(2))
    a.key("F8", wait=.8)
    a.move(1200, 760)
    rest(.6)
    yield say("Oops? Ctrl+Z", "Ctrl+Z undoes the last file action: here the deleted file comes back.", at=(1040, row(2)))
    a.key("ctrl+z", wait=1)
    rest(.8)
    yield say("Or just drag it", "Drag files to a folder or another pane. Hold Ctrl to copy, Shift to move.",
              at=(1100, 620))
    a.drag(330, row(0), 1100, 620)
    rest(1)
    yield say("Type to filter", "Start typing and the list shows only what matches. Esc shows everything again.",
              at=(330, row(0)))
    a.click(400, 760)
    a.type("w", wait=.6)
    a.type("eb", wait=1.6)
    a.key("Escape", wait=.8)


@tutorial(poster=4)
def previews(a):
    split(a, "Desktop/Kitchen renovation", "Content")
    a.click(400, 700)
    a.move(400, 760)
    yield say("Select a file, see it here", "Put a Content pane beside your files (Ctrl+Shift+P). It shows whatever you "
              "select.", at=(800, 74))
    a.click(330, row(0))
    a.move(400, 760)
    rest(.6)
    yield say("Click a header to sort", "CSV files open as a table. Click a column to sort it, filter the rows, or go to "
              "a row number.", at=(1062, 229))
    a.click(1062, 229)
    a.move(400, 760)
    rest(1)
    yield say("Make JSON readable", "The Pretty button lays out JSON that comes on one long line.", at=(1302, 120))
    a.click(330, row(1))
    a.click(1302, 120)
    a.move(400, 760)
    rest(1.2)
    yield say("Notes with diagrams", "Markdown shows tasks, tables, pictures and Mermaid diagrams.", at=(330, row(4)))
    a.click(330, row(4))
    a.move(1080, 600)
    rest(.8)
    a.scroll(8)
    rest(1)
    yield say("Drawings, sharp at any size", "SVG drawings show as pictures. The code button shows their source.",
              at=(330, row(2)))
    a.click(330, row(2))
    a.move(400, 760)
    rest(.8)
    yield say("PDFs you can fill in", "PDFs open with their bookmarks and links. Fill & Sign fills in forms and adds a "
              "signature.", at=(1328, 200))
    a.click(330, row(3))
    a.move(400, 760)
    rest(1.2)
    yield say("Letters too", "RTF documents keep their headings, tables and letterhead.", at=(330, row(5)))
    a.click(330, row(5))
    a.move(400, 760)
    rest(.6)
    yield say("A whole folder at once", "Thumbnails turns the pane into a grid of the folder.", at=(1267, 120))
    a.go(f"{H}/Pictures")
    a.click(1267, 120)
    a.move(400, 760)
    rest(2)


@tutorial(poster=4)
def views(a):
    a.go(f"{H}/Pictures")
    a.move(700, 760)
    yield say("Want to see more?", "The button at the right of the column header switches the view. Details shows the "
              "columns you choose.", at=(1418, 118))
    a.click(1418, 118)
    a.move(700, 760)
    rest(1)
    yield say("Right-click to pick columns", "Right-click the column header for more than 50 columns: times, owner, camera, "
              "lens, artist, pages.", at=(1190, 118))
    a.click(1200, 118, button=3)
    rest(.4)
    a.move(1300, 187)
    a.move(1099, 187)
    a.click(1059, 239)  # Owner off
    a.click(1059, 264)  # Group off
    a.move(1099, 187)
    a.move(1300, 187)
    a.move(1300, 239)
    a.move(1120, 239)
    a.click(1080, 293)  # Camera model
    a.click(1080, 397)  # ISO
    a.key("Escape", wait=.6)
    rest(.6)
    yield say("Sort by any column", "Click a column to sort by it, and again to turn the order around.")
    a.click(640, 118)
    a.move(700, 760)
    rest(1)
    yield say("Or only the names", "Click the view button again for List view: names in columns, so a big folder fits on "
              "one screen.", at=(1418, 118))
    a.click(1418, 118)
    a.move(700, 760)
    rest(1.4)
    yield say("Why can't I change this?", "Alt+Enter opens Properties. It says in plain words what you can do with a file, "
              "and why something is not allowed.", at=(800, 523))
    a.go(f"{H}/Documents")
    a.click(330, 314)  # budget-2026.csv: List view, still sorted Z to A
    a.key("alt+Return", wait=1.2)
    a.move(1000, 860)
    rest(1.4)
    yield say("Click for permissions", "The Permissions line opens a panel with the checkboxes, the owner and the group.",
              at=(720, 651))
    a.click(720, 651)
    a.move(1000, 860)
    rest(1.6)


@tutorial(poster=6)
def git(a):
    split(a, "Projects/plant-tracker")
    a.go(f"{H}/Projects/plant-tracker/src")
    a.click(400, 700)
    yield say("M is changed, ? is new", "Changed files are tinted, with a letter for what happened: "
              "M for modified, ? for new.", at=(1075, 268), zoom=(1050, 330, 1.3))
    rest(2)
    yield say("Open the Git pane", "Ctrl+Shift+G opens the Git pane with every change in the repository. Here it takes "
              "the place of the right-hand pane.", at=(1330, 74))
    a.kind(1389, "Git")
    a.move(1080, 640)
    rest(1)
    yield say("Lock it to this repository", "The lock keeps the Git pane on this repository while you look elsewhere.",
              at=(1384, 118))
    a.click(1384, 118)
    a.move(1200, 640)
    rest(.6)
    yield say("Add a Content pane", "Turn the left pane into a Content pane and drag the divider to give it room.",
              at=(620, 74))
    a.kind(675, "Content")
    a.drag(727, 600, 900, 600)
    yield say("Click a change to compare", "Click a changed file to see it side by side with the last commit.",
              at=(1040, 312))
    a.click(1040, 312)
    a.move(1200, 640)
    rest(1.6)
    yield say("F7 jumps through the changes", "F7 goes to the next change and Shift+F7 to the previous one. Changed words "
              "are highlighted inside the line.", at=(110, 198), zoom=(300, 380, 1.35))
    a.click(330, 178)
    for _ in range(3):
        a.key("F7", wait=.35)
    rest(.6)
    yield say("Pictures too", "A changed picture is compared as a picture: side by side, with a swipe divider, or as a map "
              "of changed pixels.", at=(1040, 252))
    a.click(1040, 252)
    a.move(1200, 640)
    rest(1.6)
    yield say("Not for Git? Ignore it", "Tick a file under Unversioned Files and choose Ignore: it goes into .gitignore and "
              "leaves the list.", at=(1018, 150))
    a.click(973, 432)
    a.click(1018, 150)
    a.move(1200, 640)
    rest(.9)
    yield say("Tick and stage", "Tick what belongs in this commit, one file or a whole group, and press Stage.",
              at=(1100, 150))
    a.click(952, 521)  # the ignored file is still ticked
    a.click(952, 191)
    a.click(952, 431)
    a.click(1100, 150)
    a.move(1200, 640)
    rest(.9)
    yield say("Write a message, commit", "Write a message and press Commit. The app runs your own git, so hooks, signing "
              "and credentials work as in a terminal.", at=(954, 830))
    a.click(1160, 800)
    a.type("Show the most overdue plants first", wait=.2)
    a.click(954, 858)
    a.move(1200, 640)
    rest(1.6)
    yield say("New branch? Type a name", "Click the branch name to switch, or type a new name to create a branch.",
              at=(960, 118))
    a.click(975, 118)
    a.type("winter-schedule", wait=.5)
    a.click(1070, 183)
    a.move(1200, 640)
    rest(1.8)


@tutorial(poster=3)
def editor(a):
    split(a, "Projects/api-server/src", "Content")
    a.click(330, row(1))
    a.move(400, 760)
    yield say("F4 starts editing", "Select a text file and press F4. The preview becomes an editor, at the line you were "
              "reading.", at=(775, 74))
    a.key("F4", wait=1)
    rest(.4)
    yield say("Fold what you don't need", "The arrows beside the line numbers fold a block of code.", at=(786, 284))
    for y in (596, 452, 284):
        a.click(786, y)
    a.move(1200, 780)
    yield say("Ctrl+F finds every match", "Ctrl+F finds text. The strip on the right shows where all matches are.",
              at=(860, 170), zoom=(1080, 380, 1.3))
    a.key("ctrl+f")
    a.type("Response", wait=.4)
    a.key("Return", wait=.4)
    a.key("Return", wait=.4)
    rest(.8)
    yield say("Done? Back to reading", "The eye button, or F4 again, goes back to the preview. Edits are saved when you "
              "leave the editor.", at=(1421, 120))
    a.click(1421, 170)
    a.click(1421, 120)
    a.move(400, 760)
    rest(.6)
    yield say("Now some notes", "Markdown works the same way: select it and press F4.", at=(330, 388))
    a.click(400, 700)
    a.go(f"{H}/Documents")
    a.click(330, 388)
    a.click(1000, 500)
    a.key("F4", wait=1)
    yield say("Live shows it as you type", "Live opens a second pane that shows the finished document while you type.",
              at=(1166, 120))
    a.click(1166, 120)
    rest(1.2)


@tutorial(poster=5)
def logs(a):
    log = HOME / "Projects/api-server/logs/server.log"
    a.go(f"{H}/Projects/api-server/logs")
    a.key("ctrl+shift+e")
    a.kind(1389, "Content")
    a.drag(727, 500, 520, 500)
    yield say("Red is an error", "Select a log file. Errors are red and warnings are amber.", at=(330, row(0)))
    a.click(330, row(0))
    a.move(400, 760)
    rest(1)
    yield say("Show only errors", "Pick a level to hide the rest.", at=(565, 162))
    a.click(565, 162)
    rest(.6)
    a.click(567, 336)
    a.move(1000, 840)
    rest(1)
    yield say("Search as you type", "Search narrows the list further. Tick .* to use a regular expression.",
              at=(670, 162))
    a.click(1155, 162)
    a.click(670, 162)
    a.type("timeout", wait=1)
    a.move(1000, 840)
    rest(.8)
    yield say("Only the last hour", "Time limits the log to the last minutes, hours or days, or to dates you type.",
              at=(546, 355))
    a.click(1155, 162)
    a.click(820, 162)
    rest(1)
    a.click(546, 355)
    rest(1)
    a.click(530, 785)
    yield say("Live tail follows the file", "Live tail shows new lines the moment they are written, also over SFTP.",
              at=(910, 162))
    a.click(910, 162)
    a.move(1000, 840)
    stop = threading.Event()
    msgs = [("INFO", "request handled"), ("INFO", "user signed in"), ("WARN", "slow query detected"),
            ("INFO", "cache refreshed"), ("ERROR", "upstream timeout"), ("INFO", "request handled")]

    def feed():
        n = 0
        while not stop.wait(.45):
            level, text = msgs[n % len(msgs)]
            stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            with log.open("a") as f:
                f.write(f"{stamp} {level:5} api: {text} id={7001 + n}\n")
            n += 1
    t = threading.Thread(target=feed, daemon=True)
    t.start()
    for _ in range(10):
        a.nudge()
        time.sleep(.4)
    yield say("Mark this moment", "Mark draws a line in the log, so you can see what came after it.", at=(1073, 162))
    a.click(1073, 162)
    a.move(1000, 840)
    for _ in range(10):
        a.nudge()
        time.sleep(.4)
    stop.set()
    t.join()
    a.click(1155, 162)  # Clear
    yield say("Old logs, still zipped", "Rotated logs open too: select a .gz file and read it. Nothing to unpack first.",
              at=(330, row(2)))
    a.click(400, 760)
    a.go(f"{H}/Projects/api-server/access")
    a.smooth = False
    a.drag(236, 700, 110, 700)  # room for the file names
    a.drag(226, 118, 350, 118)
    a.smooth = True
    a.click(330, row(2))
    a.click(1001, 162)  # Columns off: whole lines
    a.move(400, 760)
    rest(3.2)
    yield say("Select them all", "Select several logs, zipped or not, and they become one list.", at=(330, row(1)))
    a.click(330, row(0))
    a.move(400, 760)
    a.key("shift+Down", "shift+Down")
    rest(1.8)
    yield say("One search, three logs", "Search looks through all the selected logs together.", at=(805, 162))
    a.click(805, 162)
    a.type("checkout", wait=.8)
    a.move(1000, 840)
    rest(1.2)
    yield say("Only what went wrong", "The level filter works on all of them too: here, every failed checkout in three days.",
              at=(703, 162))
    a.click(703, 162)
    rest(.5)
    a.click(700, 336)
    a.move(1000, 840)
    rest(2)


@tutorial(poster=3)
def terminal(a):
    a.go(f"{H}/Projects/webshop")
    a.move(700, 700)
    yield say("T for terminal", "Ctrl+Shift+Tab, then T, opens a terminal in the folder you are in.", at=(455, 381))
    a.key("ctrl+shift+Tab", wait=1)
    a.key("t", wait=1.2)
    yield say("It starts in your folder", "Run any command-line tool, full-screen ones too.", at=(800, 130))
    a.type("ls -l", wait=.2)
    a.key("Return", wait=.8)
    rest(.4)
    yield say("New files show up at once", "The file list follows what happens in the terminal: todo.md appears by itself.",
              at=(330, 330))
    a.type("echo 'Water the basil' > todo.md", wait=.2)
    a.key("Return", wait=1)
    a.nudge()
    rest(1)
    yield say("Drop a file to paste its path", "Drag a file onto the terminal and its path is typed for you.",
              at=(1100, 520))
    a.type("wc -l ", wait=.2)
    a.drag(330, 238, 1100, 520)
    a.click(1100, 700)
    a.key("Return", wait=.8)
    rest(.4)
    yield say("Scroll back as far as you like", "Terminals keep 5,000 to 1,000,000 rows of history. Set it in Preferences, "
              "Terminal.", at=(1428, 500))
    a.type("seq 1 400", wait=.2)
    a.key("Return", wait=.8)
    a.move(1100, 500)
    a.scroll(14, 4)
    rest(.8)
    yield say("Right-click to copy and paste", "Right-click for Copy and Paste. If a program uses the mouse itself, hold "
              "Shift.", at=(1100, 400))
    a.click(1100, 400, button=3)
    rest(1.4)
    a.key("Escape")


def start_server():
    log = open(TMP / "sftp.log", "w")
    subprocess.Popen([sys.executable, str(Path(__file__).parent / "demo_sftp_server.py"), str(TMP / "sftp-root"), "2222"],
                     stdout=log, stderr=log)
    time.sleep(2)


@tutorial(poster=5, seed=start_server)
def remote(a):
    a.go(f"{H}/Documents")
    a.key("ctrl+shift+e")
    a.click(1200, 700)
    yield say("Connect to a server", "File, Connect to Server opens a connection to any SSH server.", at=(88, 479))
    a.click(25, 12)
    rest(.5)
    a.click(88, 479)
    rest(.8)
    yield say("Who and where", "Fill in the host, your user name, and a password or key file. Passwords are never written "
              "to disk.", at=(640, 268))
    a.click(760, 268)
    a.type("127.0.0.1", wait=.1)
    a.click(676, 305)
    a.key("ctrl+a")
    a.type("2222", wait=.1)
    a.click(760, 416)
    a.type("demo", wait=.1)
    a.click(760, 453)
    a.key("ctrl+a")
    a.type("/", wait=.1)
    yield say("First visit? Check the key", "The first time, compare the key with the one your server's owner gave you. If "
              "it ever changes, the app refuses to connect.", at=(724, 520))
    a.click(616, 679)
    rest(3)
    a.click(651, 573)
    rest(1.5)
    yield say("Now it's just a folder", "Browse, rename and delete as if the files were on this computer.",
              at=(1040, 178))
    a.move(1040, 260)
    rest(1)
    a.click(1040, 238, double=True)
    rest(1)
    yield say("F5 uploads", "Select a file and press F5: it is copied to the server in the background.", at=(330, row(5)))
    a.click(330, row(5))
    a.key("F5", wait=1)
    a.move(1200, 760)
    rest(1.4)
    yield say("Read files where they are", "A Content pane previews remote files too, without a copy to clean up.",
              at=(620, 74))
    a.kind(675, "Content")
    a.click(1040, 208)
    a.move(1200, 760)
    rest(1.8)


def start_media():
    paths, groups = scenes.queue_all()
    scenes.seed_media(paths, index=len(scenes.ALBUM1) + 1, position=95.0, groups=groups)


@tutorial(poster=4, seed=start_media)
def media(a):
    a.go(f"{H}/Videos")
    a.key("ctrl+shift+e")
    a.kind(1389, "Media")
    a.click(400, 700)
    yield say("Press play", "The Media pane plays music, audiobooks and video while you keep working.", at=(785, 237))
    a.click(785, 237)
    a.move(1200, 860)
    rest(1.6)
    yield say("Double-click any track", "Folders you add become albums in the playlist. Double-click a track to play it.",
              at=(870, 391))
    a.click(870, 391, double=True)
    a.move(1200, 860)
    rest(1.2)
    yield say("Everything is in this menu", "Right-click the player for the equalizer, speed, sleep timer and more.",
              at=(1087, 150))
    a.click(1087, 150, button=3)
    rest(1.8)
    a.key("Escape")
    yield say("Drop a video on the player", "Drag files onto the player to play them right away, or onto the playlist to "
              "queue them.", at=(1087, 150))
    a.drag(330, row(2), 1087, 150)
    rest(2)
    yield say("C turns on subtitles", "A subtitle file next to the video is found by itself. C turns subtitles on and off, "
              "F goes full screen.", at=(1087, 640))
    a.key("c", wait=1)
    a.move(1087, 860)
    rest(4)


@tutorial(poster=4)
def archives(a):
    a.go(f"{H}/Pictures")
    a.key("ctrl+shift+e")
    a.go(f"{H}/Desktop/Kitchen renovation")
    a.click(1200, 760)
    yield say("Press Enter on a zip", "Select a zip, 7z, tar, RAR or ISO file and press Enter.", at=(1040, row(6)))
    a.click(1040, row(6))
    a.key("Return", wait=1)
    yield say("It opens like a folder", "Walk through its folders, preview files and copy them out. Nothing is unpacked "
              "first.", at=(1040, 178))
    a.click(1040, 178, double=True)
    a.move(1200, 760)
    rest(1)
    yield say("F5 adds a file", "Copy a file into the archive from the other pane, just like into a folder.",
              at=(330, row(0)))
    a.click(330, row(0))
    a.key("F5", wait=1)
    a.move(400, 760)
    rest(.4)
    yield say("Save when you're ready", "Nothing changes in the archive until you press Save. Discard forgets the changes.",
              at=(1100, 120))
    a.click(1100, 120)
    a.move(1200, 760)
    rest(1.6)
    yield say("Zip a folder", "Right-click any selection and choose Archive to extract, compress or add a password.",
              at=(400, 369))
    a.click(400, 760)
    a.go(f"{H}/Projects")
    a.click(330, row(2), button=3)
    rest(.4)
    a.move(400, 370)
    rest(1.6)


@tutorial(poster=2)
def find(a):
    a.go(H)
    a.move(200, 760)
    yield say("Ctrl+F: find files", "Ctrl+F searches the folder you are in. Ctrl+Shift+F searches all local drives.",
              at=(720, 180))
    a.key("ctrl+f", wait=1)
    yield say("Part of a name, or *.md", "Type part of a name or a pattern, then press Enter.", at=(393, 196))
    a.type("*.md", wait=.3)
    a.key("Return", wait=1.2)
    rest(1)
    yield say("Look inside the files", "Containing finds files with these words in them.", at=(393, 243))
    a.click(553, 243)
    a.type("water", wait=.3)
    a.key("Return", wait=1.2)
    a.move(200, 760)
    rest(1)
    yield say("Too many? Filter", "Filter results narrows the list by name. Click a column to sort.", at=(944, 344))
    a.click(944, 344)
    a.type("watering", wait=.8)
    rest(.6)
    yield say("Show me where it is", "The folder button opens the folder with the file selected.", at=(434, 416))
    a.click(434, 416)
    a.move(200, 800)
    rest(1.8)


@tutorial(poster=6)
def sync(a):
    a.go(f"{H}/Photos")
    a.move(700, 700)
    yield say("Synchronize two folders", "Highlight a folder and choose File, Synchronize Folders.", at=(108, 415))
    a.click(25, 12)
    rest(.4)
    a.click(108, 415)
    rest(1)
    yield say("This one, and its backup", "Choose the two folders. Either can be on a share or a server.", at=(950, 402))
    a.drag(720, 52, 474, 22)
    a.drag(940, 839, 1436, 892)
    a.click(950, 402)
    a.type(f"{H}/Backup/Photos", wait=.3)
    a.click(700, 600)
    rest(.6)
    yield say("Say what you want", "Copy what is new, make an exact copy, or merge both ways.", at=(1000, 430))
    scenes.sync_next(a)
    a.click(700, 430)
    rest(1)
    yield say("Answer, then Next", "Deleted files go to the trash if you like, and files are compared by size and date or "
              "by content. The recommended answer is already chosen.", at=(330, 836))
    scenes.sync_next(a, 3)
    yield say("Leave out the clutter", "Files that match a pattern here are never copied.", at=(400, 480))
    a.click(32, 374)
    for pat in ("Thumbs.db", ".DS_Store"):
        a.type(pat, wait=.2)
        a.key("Return")
        a.click(32, 374)
    yield say("See it before it happens", "Review lists every copy and every delete. Nothing changes until you press Start.",
              at=(690, 576))
    scenes.sync_next(a, 2)
    rest(3)


@tutorial(poster=2)
def console(a):
    split(a, "Pictures")
    a.go(f"{H}/Projects/plant-tracker")
    a.click(400, 700)
    yield say("Open the Console", "Ctrl+Shift+J, or the terminal icon in the status bar, opens the Console.",
              at=(1395, 888))
    a.click(1395, 888)
    a.move(700, 790)
    rest(.6)
    yield say("Everything is written down", "Every file job, sync, connection and Git command is listed as it happens.",
              at=(300, 712))
    a.click(330, row(1))
    a.key("shift+Down", "shift+Down")
    a.key("F5", wait=1)
    a.move(700, 800)
    rest(1)
    yield say("Open a line for details", "Click the triangle to see each file in the job.", at=(15, 814))
    a.click(15, 814)
    a.move(700, 860)
    rest(1.2)
    yield say("Pick a source", "Show one source only: jobs, sync, SFTP, SMB, Git, phones or the network.", at=(130, 670))
    a.click(130, 670)
    rest(1)
    a.click(97, 726)
    a.move(900, 800)
    rest(.8)
    yield say("Or only what went wrong", "Choose Warnings and errors to find a problem quickly.", at=(293, 670))
    a.click(293, 670)
    rest(1.4)
    a.key("Escape")
    yield say("Save it for a bug report", "Copy or Save keeps the listed lines. Passwords never appear in the Console.",
              at=(1283, 672))
    a.move(1283, 672)
    rest(1)


@tutorial(poster=3)
def themes(a):
    split(a, "Projects/webshop/src", "Content")
    a.click(330, row(2))
    a.move(400, 760)
    yield say("Dark or light?", "Ctrl+Shift+T switches between the dark and the light theme.", at=False)
    a.key("ctrl+shift+t", wait=1.2)
    rest(.6)
    yield say("Open Preferences", "Ctrl+comma opens Preferences. Colours are under Appearance.", at=(355, 270))
    a.key("ctrl+comma", wait=1.2)
    a.click(355, 270)
    rest(.5)
    yield say("Pick your colour", "Choose an accent, or type any colour as #rrggbb.", at=(786, 389))
    for x in (642, 678, 749, 786):
        a.click(x, 389)
        rest(.3)
    yield say("Roomy or compact", "Density changes the space between rows. Minimal pane headers hide their buttons.",
              at=(574, 488))
    a.click(574, 488)
    rest(.9)
    a.click(664, 488)
    rest(.4)
    yield say("All yours", "Changes apply right away. Press Close when you are happy.", at=False)
    a.click(1085, 708)
    a.move(400, 760)
    rest(1.6)


# --- Recorder --------------------------------------------------------------------------------

def ts(s):
    return f"{int(s // 3600):02}:{int(s % 3600 // 60):02}:{s % 60:06.3f}"


def encode(name, raw, marks, end):
    OUT.mkdir(parents=True, exist_ok=True)
    base = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw)]
    n = POSTER[name]
    poster_at = (marks[n][0] if n < len(marks) else end) - .35
    jobs = [
        [*base, "-c:v", "libx264", "-crf", "28", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
         "-an", str(OUT / f"{name}.mp4")],
        ["ffmpeg", "-y", "-loglevel", "error", "-ss", f"{poster_at:.2f}", "-i", str(raw), "-frames:v", "1",
         "-c:v", "libwebp", "-quality", "84", str(OUT / f"{name}.webp")],
    ]
    procs = [subprocess.Popen(j) for j in jobs]
    if any(p.wait() for p in procs):
        raise SystemExit(f"{name}: encoding failed")
    cues = ["WEBVTT", ""]
    for i, (t, text) in enumerate(marks):
        nxt = marks[i + 1][0] if i + 1 < len(marks) else end
        cues += [f"{ts(t)} --> {ts(nxt)}", text, ""]
    (OUT / f"{name}.vtt").write_text("\n".join(cues))
    (OUT / f"{name}.json").write_text(json.dumps(
        {"duration": round(end, 1), "steps": [[round(t, 1), text] for t, text in marks]}, indent=1) + "\n")


SPEED = 1.2  # the finished video plays this much faster than it was recorded
QUIET = {"Return", "ctrl+l", "ctrl+a", "BackSpace", "End", "Home", "space", "minus", "bracketleft", "bracketright"}


def draw(name, take):
    raw, mixed = TMP / f"{name}-raw.mp4", TMP / f"{name}-mixed.mp4"
    if PROBE:
        overlay.composite(raw, None, take["steps"], take["clicks"], take["keys"], take["end"], SPEED, TMP / f"{name}-still")
        return
    overlay.composite(raw, mixed, take["steps"], take["clicks"], take["keys"], take["end"], SPEED)
    encode(name, mixed, [(s["t"], s["text"]) for s in take["steps"]], take["end"])
    mixed.unlink()
    if not REDRAW:
        raw.unlink()


def record(name):
    a = App("dark")
    if SEEDS[name]:
        SEEDS[name]()
    a.start()
    steps, done = TUTORIALS[name](a), []
    raw, rec = TMP / f"{name}-raw.mp4", None
    try:
        step = next(steps)
        time.sleep(1)
        a.smooth = True
        if not PROBE:
            rec = subprocess.Popen(
                ["ffmpeg", "-y", "-loglevel", "error", "-f", "x11grab", "-framerate", "30", "-video_size", "1440x900",
                 "-i", env()["DISPLAY"], "-c:v", "libx264", "-preset", "ultrafast", "-crf", "12", str(raw)],
                stdin=subprocess.PIPE)
            while not raw.exists() or raw.stat().st_size == 0:  # the first frame is time 0
                time.sleep(.02)
        t0 = time.time()
        a.clicks, a.keys = [], []
        while step:
            step = step if isinstance(step, dict) else say(step, step)
            step["t"] = max(0, time.time() - t0)
            done.append(step)
            following = next(steps, None)
            # Time to read the balloon: a step never goes by faster than this.
            time.sleep(max(0, 1 + len(step["balloon"]) / 16 - (time.time() - t0 - step["t"])))
            if PROBE:
                a.raw(f"{name}-{len(done):02d}")
            step = following
        time.sleep(.8)
        end = time.time() - t0
    finally:
        if rec:
            rec.communicate(b"q")
        a.stop()
    if rec:
        clicks = [(t - t0, x, y) for t, x, y in a.clicks]
        for i, s in enumerate(done):
            stop = done[i + 1]["t"] if i + 1 < len(done) else end
            if s["at"] is None:
                s["at"] = next(((x, y) for t, x, y in clicks if s["t"] <= t < stop), None)
        keys = [(t - t0, k) for t, k in a.keys if k not in QUIET]
        for s in done:
            s["t"] /= SPEED
        end /= SPEED
        take = {"steps": done, "clicks": [(t / SPEED, x, y) for t, x, y in clicks],
                "keys": [(t / SPEED, k) for t, k in keys], "end": end}
        if KEEP:
            (TMP / f"{name}-take.json").write_text(json.dumps(take))
        else:
            draw(name, take)
    print(f"{name}: {len(done)} steps, {end:.0f} s")


if __name__ == "__main__":
    if len(sys.argv) < 2 or set(sys.argv[1:]) - set(TUTORIALS):
        sys.exit(f"{__doc__}\nTutorials: {', '.join(TUTORIALS)}")
    for tutorial_name in sys.argv[1:]:
        if REDRAW:
            draw(tutorial_name, json.loads((TMP / f"{tutorial_name}-take.json").read_text()))
        else:
            record(tutorial_name)
