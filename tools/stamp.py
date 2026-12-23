#!/usr/bin/env python3
"""Write the shared header and footer into every page, and the film steps into the film pages.

Usage: tools/stamp.py        (run it after changing HEADER or FOOTER below, or after recording a tutorial)

The HTML files stay the source and nothing runs at deploy time: this only replaces the
<header class="top">, <footer class="foot"> and <ol class="steps"> blocks in place.
"""
import html
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GH = "https://github.com/FileManagerUltra/FileManagerUltra"
NAV = [("features.html", "Features"), ("docs/index.html", "Documentation"), ("sync.html", "Sync"),
       ("roadmap.html", "Roadmap"), (GH, "GitHub")]

BRAND = '''<a class="brand" href="{r}index.html" aria-label="FileManagerUltra home"><img src="{r}assets/emblem.svg" alt="" width="39" height="45"><span>FILEMANAGER<b>ULTRA</b></span></a>'''

HEADER = '''<header class="top">
    ''' + BRAND + '''
    <nav aria-label="Main">
{nav}
    </nav>
    <div class="theme-toggle" role="group" aria-label="Theme">
      <button type="button" data-mode="auto" aria-pressed="true">Auto</button>
      <button type="button" data-mode="light" aria-pressed="false">Light</button>
      <button type="button" data-mode="dark" aria-pressed="false">Dark</button>
    </div>
    <a class="btn" href="{r}download.html"{dl}>Download</a>
  </header>'''

FOOTER = '''<footer class="foot">
    <div class="cols">
      <div>
        ''' + BRAND + '''
        <p>Free and open source under the <a href="{gh}/blob/main/LICENSE"><u>Apache License 2.0</u></a>. In beta.</p>
      </div>
      <div><h2>The app</h2><ul>
        <li><a href="{r}features.html">Features</a></li>
        <li><a href="{r}sync.html">Synchronize Folders</a></li>
        <li><a href="{r}download.html">Download</a></li>
        <li><a href="{r}install.html">Install</a></li>
      </ul></div>
      <div><h2>Learn</h2><ul>
        <li><a href="{r}docs/index.html">Documentation</a></li>
        <li><a href="{r}docs/index.html#watch">Tutorial films</a></li>
        <li><a href="{r}docs/shortcuts.html">Keyboard shortcuts</a></li>
        <li><a href="{r}docs/troubleshooting.html">Troubleshooting</a></li>
      </ul></div>
      <div><h2>The project</h2><ul>
        <li><a href="{gh}">App on GitHub</a></li>
        <li><a href="{gh}/blob/main/CHANGELOG.md">Changelog</a></li>
        <li><a href="{gh}/issues">Report an issue</a></li>
        <li><a href="https://github.com/sponsors/FileManagerUltra">Sponsor</a></li>
        <li><a href="{gh}Site">This site's source</a></li>
      </ul></div>
    </div>
  </footer>'''


def swap(text, pattern, new, path):
    out, n = re.subn(pattern, lambda _: new, text, flags=re.S)
    if n != 1:
        raise SystemExit(f"{path}: expected one match for {pattern}, found {n}")
    return out


def main():
    for page in sorted([*ROOT.glob("*.html"), *ROOT.glob("docs/*.html")]):
        rel = page.relative_to(ROOT).as_posix()
        r = "../" * rel.count("/")
        nav = []
        for href, label in NAV:
            here = href == rel or (href == "docs/index.html" and rel.startswith("docs/"))
            url = href if href.startswith("http") else r + href
            nav.append(f'      <a href="{url}"{" aria-current=" + chr(34) + "page" + chr(34) if here else ""}>{label}</a>')
        dl = ' aria-current="page"' if rel == "download.html" else ""
        text = page.read_text()
        new = swap(text, r'<header class="(?:top|site)">.*?</header>', HEADER.format(r=r, nav="\n".join(nav), dl=dl), rel)
        new = swap(new, r'<footer(?: class="foot")?>.*?</footer>', FOOTER.format(r=r, gh=GH), rel)
        if '<ol class="steps">' in new:
            info = json.loads((ROOT / f"assets/video/tutorials/{page.stem}.json").read_text())
            items = "\n".join(f'            <li><button type="button" data-t="{t:.1f}">{html.escape(s, quote=False)}</button></li>'
                              for t, s in info["steps"])
            new = swap(new, r'<ol class="steps">.*?</ol>', f'<ol class="steps">\n{items}\n          </ol>', rel)
        if new != text:
            page.write_text(new)
            print("updated", rel)


if __name__ == "__main__":
    main()
