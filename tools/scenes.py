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


def row(i):
    return 208 + 30 * i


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
    a.key("ctrl+a")
    return "thumbs"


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
    a.click(1384, 118)  # stay on this repository
    a.kind(675, "Content")
    a.drag(727, 600, 900, 600)


@scene
def git_pane(a):
    git_layout(a)
    a.click(1040, 312)
    a.move(1200, 640)
    time.sleep(1.5)
    return "git-pane"


@scene
def git_picture(a):
    git_layout(a)
    a.click(1040, 252)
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
    a.click(15, 814)
    a.move(700, 860)
    time.sleep(1)
    return "console"


def wall(a, i, name):
    """One preview for the wall on the home page: only the Content pane is kept (see crop in shot)."""
    a.go(f"{H}/Desktop/Kitchen renovation")
    a.key("ctrl+shift+e")
    a.kind(1389, "Content")
    a.click(330, row(i))
    a.move(400, 760)
    time.sleep(1.5)
    return name


for _i, _n in ((4, "plan"), (0, "costs"), (3, "form"), (2, "floorplan"), (5, "quote")):
    SCENES[f"wall_{_n}"] = lambda a, i=_i, n=_n: wall(a, i, f"wall-{n}")
CROP = {"wall-video": (742, 106, 1428, 487), "wall-": (736, 140, 1432, 874)}


@scene
def terminal(a):
    a.go(f"{H}/Projects/webshop")
    a.key("ctrl+shift+e")
    a.click(400, 300)
    a.key("ctrl+shift+o")
    a.click(330, 694)  # README.md in the lower Files pane
    a.kind(1389, "Preview")
    a.click(330, 694)
    a.kind(655, "Terminal", btn_y=74)
    a.click(330, 300)
    for cmd in ["cd ~/Projects/webshop", "git status -sb", "git log --oneline"]:
        a.type(cmd)
        a.key("Return", wait=0.8)
    a.click(330, 694)
    a.click(1304, 120)  # turn the Diff view off to show the rendered Markdown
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
    a.type("opencode")
    a.key("Return", wait=6)
    a.click(300, row(2))
    a.move(700, 700)
    return "ai-workflow"


@scene
def pdf(a):
    files_preview(a, "Documents", 2)
    a.click(1371, 215)  # Fill & Sign
    fields = [(1087, 311, "Maria Jansen"), (1087, 369, "12 Orchard Lane"),
              (1087, 427, "1234 AB Greenfield"), (1087, 485, "maria@example.com"),
              (1087, 543, "06 1234 5678"), (1223, 602, "1 March 2027"),
              (1087, 738, "Near the water tap, please.")]
    for x, y, text in fields:
        a.click(x, y)
        a.type(text)
    a.click(930, 602)
    a.click(890, 658)  # "Full plot, 100 m2" in the list
    for x, y in [(825, 665), (1098, 665), (1235, 665), (825, 811)]:
        a.click(x, y)
    a.click(1370, 290)  # Signature
    a.click(609, 345)  # Type
    a.click(712, 497)
    a.type("Maria Jansen")
    a.click(575, 543)  # Use and place
    a.move(1000, 500)
    a.scroll(6, 5)
    a.click(952, 656)  # place the signature
    a.click(1220, 635)
    a.type("2 December 2026")
    a.move(1250, 800)
    return "pdf"


@scene
def csv(a):
    files_preview(a, "Documents", 4)
    a.drag(727, 450, 330, 450)
    a.click(605, 163)
    a.click(570, 454)  # column: status
    a.click(430, 163)
    a.type("delivered")
    a.click(1140, 207)  # sort by total
    a.click(1140, 207)  # descending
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


SEEDS["wall_video"] = SEEDS["player_menu"] = SEEDS["subtitles"] = SEEDS["equalizer"] = SEEDS["video"]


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
def wall_video(a):
    video(a)
    return "wall-video"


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
    a.drag(720, 52, 474, 22)
    a.drag(940, 839, 1436, 892)
    a.click(950, 402)
    a.type(right if right.startswith(("/", "sftp:")) else f"{H}/{right}")
    a.click(700, 600)  # leave the field so Next enables
    time.sleep(1.0)
    a.move(150, 800)
    time.sleep(1.0)


def sync_next(a, n=1):
    for _ in range(n):
        a.click(153, 817)
        time.sleep(0.8)
        a.move(700, 640)
        time.sleep(0.6)


def sync_guided(a, goal=1):
    """Walk the guided steps to Review; goal 0 copy, 1 exact copy, 2 merge."""
    sync_open(a)
    sync_next(a)
    a.click(700, 360 + 70 * goal)
    sync_next(a, 3)  # goal, deleting, compare
    a.click(32, 374)
    for pat in ("Thumbs.db", ".DS_Store"):
        a.type(pat)
        a.key("Return")
        a.click(32, 374)
    a.key("Escape") if False else None
    sync_next(a, 2)  # leave out, keep in sync -> compare and review
    time.sleep(2.5)
    a.move(700, 700)


@scene
def sync_goal(a):
    sync_open(a)
    sync_next(a)
    a.click(700, 430)
    a.move(700, 640)
    return "sync-goal"


@scene
def sync_review(a):
    sync_guided(a, goal=1)
    return "sync-review"


def sync_advanced_open(a, goal_y=369):
    sync_open(a)
    a.click(305, 87)
    time.sleep(1)
    a.move(700, 800)
    a.drag(720, 56, 720, 26)
    a.drag(1431, 824, 1436, 893)
    a.click(325, 275)
    time.sleep(0.6)
    a.move(330, goal_y - 10)
    time.sleep(0.4)
    a.click(262, goal_y)
    a.click(325, 396)
    a.type("Thumbs.db, .DS_Store")
    a.click(70, 490)  # Compare
    time.sleep(3)
    a.move(700, 860)


@scene
def sync_advanced(a):
    sync_advanced_open(a)
    a.click(219, 325)  # Change settings
    a.move(600, 880)
    return "sync-advanced"


@scene
def sync_conflict(a):
    sync_advanced_open(a)
    a.click(259, 387)  # Conflicts tab
    time.sleep(0.8)
    a.click(720, 501)
    time.sleep(0.8)
    a.move(1000, 520)
    return "sync-conflict"


@scene
def sync_tree(a):
    sync_advanced_open(a, goal_y=340)
    a.click(1397, 743)  # expand the list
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
    a.click(1421, 888)  # open the Activity panel from the status bar
    time.sleep(1)
    a.move(700, 500)
    sync_open(a, right="sftp://demo@127.0.0.1:2222/backups/Photos")
    sync_next(a)
    a.click(700, 360)
    sync_next(a, 4)
    a.click(700, 434)  # keep in sync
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
    a.click(266, 723)
    a.key("ctrl+a")
    a.type("Photos to server")
    a.click(700, 640)
    a.click(1323, 800)  # Start and keep in sync
    a.click(1377, 61)  # minimize (the window sits 36 px lower once it runs)
    time.sleep(0.4)
    a.move(900, 500)
    return "sync-activity"


def column_menu(a, group_y, items, sub_x, dy=0):
    """Toggle Details columns: open the header menu, hover a group, click items in it.

    The y values are for a pane whose column header is at y 118; dy moves them down.
    """
    a.click(1200, 118 + dy, button=3)
    time.sleep(0.6)
    a.move(1300, group_y + dy)
    time.sleep(0.6)
    a.move(sub_x + 40, group_y + dy)
    for y in items:
        a.click(sub_x, y + dy)
        time.sleep(0.3)
    a.key("Escape")


@scene
def details(a):
    a.go(f"{H}/Pictures")
    a.click(1418, 118)  # view button: Regular -> Details
    a.move(600, 500)
    time.sleep(1)
    a.drag(236, 500, 196, 500)  # narrower folder tree
    column_menu(a, 135, [187], 1060)  # off: Type
    column_menu(a, 187, [186, 239, 264], 1059)  # off: Permissions, Owner, Group
    column_menu(a, 161, [161, 239], 1092)  # off: Modified; on: Date taken
    column_menu(a, 213, [239], 1151)  # Dimensions
    column_menu(a, 239, [293, 319, 345, 371, 397], 1080)  # model, lens, exposure, f, ISO
    a.drag(628, 118, 430, 118)  # narrower Name column, so every column fits
    a.click(300, 328)  # glacier.jpg
    a.key("ctrl+shift+o")  # split down: an album with its music tags
    a.go(f"{H}/Music/Northern Lights Ensemble/Tidal Hours")
    a.click(1418, 544)  # Details, with the columns of the pane it was split from
    a.move(600, 800)
    time.sleep(1)
    d = 426
    a.click(1200, 118 + d, button=3)
    a.click(1300, 329 + d)  # Reset to default columns
    column_menu(a, 135, [187], 1060, d)  # off: Type
    column_menu(a, 187, [186, 239, 264], 1059, d)  # off: Permissions, Owner, Group
    column_menu(a, 161, [161], 1092, d)  # off: Modified
    # Audio opens upward here: Artist, Album, Track, Year, Genre, Duration, Bitrate
    column_menu(a, 265, [y - d for y in (431, 457, 509, 561, 587, 613, 639)], 1120, d)
    a.drag(628, 118 + d, 430, 118 + d)
    a.click(300, 664)  # 02 Saltwater.mp3
    a.move(600, 800)
    time.sleep(1.5)
    return "details"


@scene
def properties(a):
    # budget-2026.csv is read-only (0444) in the demo home, so Access explains a "no"
    a.go(f"{H}/Documents")
    a.click(330, row(1))
    a.key("alt+Return", wait=1.5)
    a.click(720, 651)  # the Permissions line opens the panel beside the window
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
                a.shot(out, None if n.startswith("accent") else theme,
                       next((c for k, c in CROP.items() if out.startswith(k)), None))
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
