#!/usr/bin/env python3
"""Stamp <lastmod> in the Azl sitemaps from real git history.

For every <loc> in a sitemap, map the URL to the file that serves it and set
<lastmod> to the date of the last commit that touched that file. Nothing else
in the sitemap changes: same URLs, same order, same hreflang and image blocks.

Run from the repo root after any content or metadata change:

    python3 tools/gen_sitemap_lastmod.py            # rewrites both sitemaps
    python3 tools/gen_sitemap_lastmod.py --dry-run  # show what would change

Files that are not tracked yet fall back to today's date, because they are new.
"""
import re
import subprocess
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITEMAPS = ["sitemap.xml", "sitemap-priority.xml"]
BASE = "https://azlalmadina.site/"


def url_to_path(url: str) -> str:
    path = url[len(BASE):] if url.startswith(BASE) else url.split("://", 1)[-1].split("/", 1)[-1]
    path = path.split("?")[0].split("#")[0]
    if path in ("", "/"):
        return "index.html"
    if path.endswith("/"):
        path += "index.html"
    return path


def last_commit_date(path: str, cache: dict) -> str:
    if path in cache:
        return cache[path]
    try:
        out = subprocess.run(
            ["git", "log", "-1", "--format=%cs", "--", path],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout.strip()
    except subprocess.CalledProcessError:
        out = ""
    if not out:
        out = date.today().isoformat()
    cache[path] = out
    return out


def process(name: str, dry: bool) -> int:
    f = ROOT / name
    if not f.exists():
        print(f"skip {name}: not found")
        return 0
    text = f.read_text(encoding="utf-8")
    cache: dict = {}
    changed = 0

    def fix(match: re.Match) -> str:
        nonlocal changed
        block = match.group(0)
        loc = re.search(r"<loc>([^<]+)</loc>", block)
        if not loc:
            return block
        new_date = last_commit_date(url_to_path(loc.group(1)), cache)
        old = re.search(r"<lastmod>([^<]*)</lastmod>", block)
        if old and old.group(1) == new_date:
            return block
        changed += 1
        if old:
            return block.replace(f"<lastmod>{old.group(1)}</lastmod>", f"<lastmod>{new_date}</lastmod>", 1)
        return block.replace("</loc>", f"</loc><lastmod>{new_date}</lastmod>", 1)

    new_text = re.sub(r"<url>.*?</url>", fix, text, flags=re.S)
    print(f"{name}: {changed} lastmod values {'would change' if dry else 'changed'}")
    if changed and not dry:
        f.write_text(new_text, encoding="utf-8")
    return changed


def main() -> int:
    dry = "--dry-run" in sys.argv
    total = sum(process(name, dry) for name in SITEMAPS)
    print(f"total {total}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
