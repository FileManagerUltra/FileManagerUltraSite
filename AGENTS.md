# AGENTS.md: FileManagerUltraSite

Marketing/documentation website for **FileManagerUltra** (app repo: `FileManagerUltra/FileManagerUltra`, local checkout `/home/remko/code/personal/FileManagerUltra`), published with GitHub Pages from this repo (`FileManagerUltra/FileManagerUltraSite`).

## Product in one paragraph

A cross-platform (Linux, macOS, Windows) multi-pane file manager written in Rust with a native `eframe`/egui UI (no Electron, no webview). Unlimited split panes, local/SMB/SFTP behind one `Vfs`, drag & drop (Ctrl = copy, Shift = move), background jobs with progress/conflicts/cancel, trash with undo, terminal panes, a Media pane (audio/video, subtitles, DVD images, equalizer, audiobooks), rich Markdown/image/log previews, Git status and diff view, Synchronize Folders (Update/Mirror/Two-way, keep in sync), dark/light themes. Beta, Apache 2.0 licensed. Product copy, feature list, install steps and architecture live in `context/` (snapshots copied from the app repo; refresh them when the product changes).

## Layout

```text
index.html            landing page: hero with the tour video, workspace tabs, file picker, Git, sync and terminal, download
features.html         screenshot sections: views & Details, archives, editor, previews & Git, Media, terminal & AI, SFTP/SMB, themes
sync.html             Synchronize Folders: guided setup, modes, review, keep in sync, safety, FAQ
download.html         which file to pick and how each installer is signed
install.html          per-OS install, ffmpeg for video, project status
roadmap.html          planned work: next release, now, next, later
docs/index.html       Documentation: the films and the manual
docs/<film>.html      one page per tutorial film (panes, files, views, previews, editor, git, terminal, logs, console, remote, media, archives, find, sync, themes)
docs/<topic>.html     the manual (first-steps, panes-and-workspaces, files-and-folders, content-pane, …, privacy-and-security)
assets/               shared CSS/JS/images (no build step, no JS framework, relative URLs only)
assets/screens/       screenshots (dark + light)
assets/video/         tour for the home page (demo.mp4, poster.webp, demo.vtt)
assets/video/tutorials/  the films: <name>.mp4, .webp (poster), .vtt (captions), .json (steps)
assets/fonts/         self-hosted fonts (Atkinson Hyperlegible Next and Mono, Anton) and their licences
tools/                scripts that regenerate demo data, screenshots and video from the real app
context/              product docs copied from the app repo (read-only reference)
.github/workflows/    Pages deployment
```

## Rules

1. **Plain static HTML/CSS** with minimal vanilla JS. No bundlers, no CDNs, no trackers, no external fonts (self-host or system fonts); the site must work offline from a checkout.
2. **Relative URLs only**: the site is served from the custom domain `filemanagerultra.com` (set in `CNAME`), and may also be reached under `/FileManagerUltraSite/`.
3. **Screenshots come from the real app**, never mockups. Use `tools/make_demo_data.py` for a deterministic fake home directory (no personal data in any image), capture under Xvfb, and provide dark and light variants.
4. **Accessibility and speed**: alt text on every image, `<video>` with poster and captions/controls, `loading="lazy"` for below-the-fold images, WebP/optimised PNG, respect `prefers-color-scheme` and `prefers-reduced-motion`.
5. **Don't invent features.** Claims must match `context/product-readme.md` and the app's `CHANGELOG.md`. Status is "beta" (latest release 0.7.0, shown on `install.html#status`); keep it in sync with the app's README and tags. Features that are only in the changelog's `[Unreleased]` section get a `<span class="tag">Next release</span>` until they ship. Download links point to the GitHub Releases page.
6. Product name comes from the app's brand (`FileManagerUltra`); keep it in one place in templates where practical.
7. Never commit large raw recordings; commit only the final optimised video/screenshots.

## Release checklist

With every app release, one "Site for release X.Y.Z" commit updates:

- [ ] The version: `install.html#status` ("latest release"), `softwareVersion` in the JSON-LD of `index.html`, the download line near the end of `sync.html`, the home page (`#get` heading), and "latest release" in rule 5 above.
- [ ] `download.html`: the version and release date at the top, and the four direct download links (`releases/download/vX.Y.Z/<file>`, file names include the version) with their file names and sizes (`gh release view vX.Y.Z --json assets`). Check that each link answers 302.
- [ ] The "New in X.Y.Z" link beside the buttons in the `index.html` hero: the release's headline feature, linking to its card or section id on `features.html` or `sync.html`.
- [ ] Features: cards or sections for what shipped, each saying "New in X.Y.Z"; drop the `Next release` tag from features that shipped.
- [ ] `docs/`: the manual pages for what changed (`shortcuts.html`, `preferences.html` and `file-types.html` are complete lists), and a new take of any film whose screens changed.
- [ ] `roadmap.html`, as described below.
- [ ] The `<lastmod>` dates in `sitemap.xml`.
- [ ] The `context/` snapshots, copied from the release tag (`CHANGELOG.md`, `README.md`, `ROADMAP.md`, `docs/install.md`).

## Keeping the roadmap current

`roadmap.html` is the public roadmap. Its sources are the app's `ROADMAP.md` (snapshot in `context/product-roadmap.md`), `docs/roadmap.md` ("Current focus") and the `[Unreleased]` section of `CHANGELOG.md`. The app's `ROADMAP.md` can lag behind, so check it against the changelog: drop anything that has shipped, and don't add plans that appear in none of those files.

Update it:

- **With every release** (the "Site for release X" commit): move what shipped out of the page, refill *Ready for the next release* from the new `[Unreleased]` section (or remove that section when it is empty), and review *Now*.
- **Whenever the app's `ROADMAP.md` or `docs/roadmap.md` changes**: copy `ROADMAP.md` to `context/product-roadmap.md` and update the page to match.
- Each time, set the "Last updated" `<time>` near the top of the page to the date of the update, and say which release it follows.

## Regenerating media

```sh
# in the app repo
CARGO_TARGET_DIR=target/agent-site cargo build --release -p fm-app
# here
python3 tools/make_demo_data.py /dev/shm/home      # fake home dir (needs Pillow and ffmpeg)
```

Capture runs the release binary under `Xvfb` with `HOME=/dev/shm/home` and `XDG_*` pointed inside it, driven by `xdotool`, recorded with `ffmpeg -f x11grab`. (No root needed: `apt-get download xvfb xdotool …` and `dpkg -x` into a temp dir, then add it to `PATH`/`LD_LIBRARY_PATH`.)

## Reporting app bugs

Bugs or rough edges in the app that you notice while capturing media or checking claims go in the app repo's `tests/findings.md` (`../FileManagerUltra/tests/findings.md` from this repo), not in this repo. Add a numbered section per finding with severity, steps, expected and actual results, and the build you used (commit or tag). Once a fix lands, add a short retest note under that finding. Don't put a feature on the site that a finding shows is broken until the fix has shipped.

## Before you finish

Open every page locally, including the ones in `docs/` (`python3 tools/serve.py . 8330`; unlike `http.server` it answers byte ranges, which jumping to a step in a film needs), check dark and light, narrow (360 px), normal and ultra-wide (3400×1400; its layout starts at 2000 px in `assets/style.css`) widths, and that every link/asset resolves. Commit with the `Co-authored-by: Copilot <223556219+Copilot@users.noreply.github.com>` trailer.

## Extra media notes

- `tools/demo_sftp_server.py` (asyncssh, user/password `demo`, port 2222) serves fake data for the SFTP screenshots.
- **Films:** `python3 tools/tutorials.py <name>…` records a film with its captions and steps. Each script is a generator: `yield say("Balloon", "Step text", at=(x, y))` starts a step; `at` is what the balloon points to. `tools/overlay.py` draws the clicks, key caps and balloons, and looks at the footage to place them where they cover nothing that matters; don't place them by hand. `KEEP=1` only records and keeps the take, `REDRAW=1` draws the film from it, and `REDRAW=1 PROBE=1` gives one finished still per step in seconds (needs numpy and Pillow). `PROBE=1` writes one still per step instead; use it to check positions first. Record at most four at a time: a busy machine loses key presses, and the film then shows the wrong folder. Look at every take before you copy it in. Then run `tools/stamp.py`, and `tools/tour.py` if the film is in the tour.
- **Sandbox for captures:** run them under `bwrap` with the demo home mounted at `/home/demo`, an empty `/tmp`, and a private network namespace (loopback only). Then no screenshot can show your own account, folders or network. Mount the app, `tools/` and the capture programs under `/run`: mounts elsewhere show up as devices in the sidebar.
- Keep the demo home at `/dev/shm/home`: the folder tree shows the siblings of every ancestor, and `/tmp` is full of real user/session names. `/dev/shm` is empty and its siblings are device nodes.
- The header and footer are repeated in every page. Change them in `tools/stamp.py` and run it: it rewrites them in all pages, and fills the step list of each film page from its `.json`. The HTML in the repo stays the source; nothing runs at deploy time. `index.html` has a tiny inline script that forwards old one-page anchors (`#install`, `#screenshots`, …) to the new pages.
- Screenshot `<picture>` sources intentionally alternate: most match the page theme, every other one shows the opposite theme so readers see both (this is stated in the Features intro).
- Capture gotchas: there is no window manager, so call `xdotool windowfocus --sync <win>` before typing; egui repaints only on input, so nudge the pointer before each capture; resizing the window afterwards leaves a stale GL surface, so set `[window_geometry] size = [1440.0, 900.0]` in `$XDG_CONFIG_HOME/filemanagerultra/prefs.toml` before launch (and `check_updates = false`). Set the theme with `theme = "dark"` there, or toggle Ctrl+Shift+T and then nudge the pointer.
- Media scenes: seed `$XDG_CONFIG_HOME/filemanagerultra/media-queue.json` (mode 600; `paths`, `index`, `position`, `groups` for playlist folders, `items` for audiobook positions) instead of building the playlist by hand. Give the app a private `XDG_RUNTIME_DIR` and a `~/.asoundrc` with `pcm.!default { type null }` so demo audio never reaches real speakers; the null sink drains faster than real time, so pause right after Play. Stop only the instance you started (track its PID), never `pkill` by name: the user may be running the app.
- Sync scenes (`sync.html`): `make_demo_data.py` builds `~/Photos` and an older `~/Backup/Photos` that differ in every way the grid can show (new, newer, only in the backup, a removed folder, files edited on both sides for Two-way conflicts, `Thumbs.db`/`.DS_Store` to leave out). Compare only; never run Synchronize on that pair, or regenerate it afterwards. Copies on `/dev/shm` finish too fast to catch progress, so the Activity shot syncs to the demo SFTP server (`sftp://demo@127.0.0.1:2222/backups/Photos`) with Keep in sync ticked (that compare opens the sign-in and the host key prompt, then asks to Start syncing), after adding ~800 files of 150–350 KB in a temporary `Photos/Camera roll 2024` (remove it again); capture a second or so after minimizing. Drag the sync window's title and resize grip to fill the screen; since 0.3.0 its list grows with the window, so the guided Back/Next buttons sit near the bottom.
- PDF and CSV scenes (`features.html#pdf`, `#csv`): `make_demo_data.py` writes a fillable form, `Documents/garden-plot-application.pdf` (text fields, a list, checkboxes and a signature field; it draws its own field frames because the app does not paint `/MK` backgrounds), and `Documents/orders-2026.csv` (4,000 orders with long notes for the Record panel). Fill the form by clicking fields and typing; a Type signature looks better than one drawn with xdotool. Discard afterwards, never save. In the CSV shot keep a filter that leaves over 999 rows (finding 13: with fewer matches four-digit row numbers lose their first digit), and drag the pane divider so the Files pane is narrow: the Record panel takes about 400 px.
- Archive and editor scenes (`features.html#archives`, `#editor`, since 0.4.0): `make_demo_data.py` writes real archives, `Documents/archive-2025.zip` (Year in review.md, Photos, Letters, Receipts) and `Downloads/website-backup.tar.gz`, plus `Projects/api-server/src/routes.rs` for the editor. Open archives by typing the path into the address bar (Ctrl+L, e.g. `…/archive-2025.zip/Photos`). For the changes shot, F5 three pictures from `Pictures` into the zip, capture the Save bar, then Discard; never Save. Editor shots: fold lines 6, 13 and 19 and search for `Response`; the live shot types two checklist lines into `Documents/README.md` with Live open. Undo them before leaving the editor (leaving saves), and restore the file afterwards if it was saved.
- Privacy when capturing: start the app with `USER=demo LOGNAME=demo`, or the Connect to Server dialog fills in your real user name. Put a stub `xdg-open` first in `PATH` for the media tip scene (double-clicking a song "opens it in the default app"). Don't retake the Network shot on your own LAN: the pane lists real host names. Since 0.3.2 minimizing the sync window no longer opens the Activity panel, so open it from the status bar icon before opening Synchronize Folders for the Activity shot.
- Owner names (since 0.5.0): the Details view's Owner and Group columns and the owner pickers in Properties read `/etc/passwd` and `/etc/group` directly, so they would show your real account name and every user on the machine. Build `tools/demo_user.c` (`gcc -shared -fPIC -O2 -o /tmp/demo_user.so tools/demo_user.c -ldl`); while that file exists, `capture.py` preloads it into the app and points it at a demo passwd/group (root, a few system accounts, and `demo` with your uid), so every owner shows as `demo`. Check a Details or Properties shot for your user name before committing it.
- Details and Properties scenes (`features.html#details`, `#properties`, since 0.5.0): `make_demo_data.py` gives the pictures in `~/Pictures` made-up EXIF (fictional Lumora and Kestrel cameras, lens, exposure, date taken) and makes `Documents/budget-2026.csv` read-only (0444) so Properties explains a "not allowed". A pane split from a Details pane starts in Regular view but takes the other pane's columns when switched to Details, so the scene resets them first. The column menu stays open while you toggle columns; a submenu near the bottom of the screen opens upward.
- Since 0.5.0 each pane header has a maximize button left of the close button, which pushes the pane-type dropdown 40 px left; `App.kind()` takes the old x and corrects it, and "Preview" is called "Content" in the dropdown.
- Shareable anchors: every feature block (`.feature` or `.card`) on `features.html` and `sync.html`, and every section with an `id`, has a heading that links to itself (`<a class="self" href="#id">`, a "#" shows on hover). Links like `features.html#pdf` go out in release notes, so never rename or remove an id once published; give each new feature its own short id.
- `assets/theme.js` powers the Auto/Light/Dark toggle (swaps `data-theme` and the `<picture>` source media).
- Look: ink, bone and orange (`--ink`, `--bone`, `--orange` in `assets/style.css`), slanted Anton capitals for headings only, the shield (`assets/emblem.svg`: the app's own yellow folder with the blue pane, cut by a lightning bolt; keep those colours), hard shadows, and comic touches in `docs/` only. `.ink` forces the dark colours on a section. Orange on bone is too light for text: use `--link`.
- `assets/site.js`: the workspace and file tabs and the tour on the home page, the steps and the "Your turn" list on film pages, and the watched meter (kept in `localStorage`, never sent).
