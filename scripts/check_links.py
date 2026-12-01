#!/usr/bin/env python3
"""Check every internal link in the repo's Markdown files.

Checks relative links to files and folders, and #anchors against the headings of
the target file (GitHub's slug rules). External http(s) and mailto links are
listed with --external but never fetched, so the check is offline and stable.

Exit code 0 when every internal link resolves, 1 otherwise.

Usage:
  python3 scripts/check_links.py            # check the repo this script lives in
  python3 scripts/check_links.py ROOT       # check another tree
  python3 scripts/check_links.py --external # also list external links
"""

from __future__ import annotations

import argparse
import os
import re
import sys
from urllib.parse import unquote

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__"}
FENCE = re.compile(r"^\s*(```|~~~)")
INLINE_CODE = re.compile(r"`+[^`]*`+")
# [text](target "title") and ![alt](target); target may be wrapped in <>.
LINK = re.compile(r"!?\[(?:[^\[\]]|\[[^\]]*\])*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REF_DEF = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(\s+\"[^\"]*\")?\s*$")
HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
HTML_ANCHOR = re.compile(r"<a\s+[^>]*(?:name|id)=\"([^\"]+)\"", re.I)


def slugify(text: str) -> str:
    """GitHub heading slug: lowercase, drop punctuation except - and _, spaces to -."""
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)  # links keep their text
    text = text.replace("`", "").strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def markdown_lines(path: str):
    """Yield (line_number, text) outside fenced code blocks, inline code removed."""
    in_fence = False
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if not in_fence:
                yield n, INLINE_CODE.sub("", line)


_anchor_cache: dict[str, set[str]] = {}


def anchors(path: str) -> set[str]:
    if path in _anchor_cache:
        return _anchor_cache[path]
    seen: dict[str, int] = {}
    found: set[str] = set()
    for _, line in markdown_lines(path):
        for name in HTML_ANCHOR.findall(line):
            found.add(name)
        m = HEADING.match(line)
        if not m:
            continue
        slug = slugify(m.group(2))
        if slug in seen:
            seen[slug] += 1
            found.add(f"{slug}-{seen[slug]}")
        else:
            seen[slug] = 0
            found.add(slug)
    _anchor_cache[path] = found
    return found


def markdown_files(root: str) -> list[str]:
    out = []
    for dirpath, dirs, names in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d not in SKIP_DIRS)
        out += [os.path.join(dirpath, n) for n in sorted(names) if n.lower().endswith(".md")]
    return out


def check_target(src: str, target: str, root: str) -> str | None:
    """Return an error message, or None when the link resolves."""
    if re.match(r"^[a-z][a-z0-9+.\-]*:", target, re.I):  # http:, https:, mailto:, etc.
        return None
    path_part, _, frag = target.partition("#")
    path_part = unquote(path_part)
    if path_part.startswith("/"):
        dest = os.path.normpath(os.path.join(root, path_part.lstrip("/")))
    elif path_part:
        dest = os.path.normpath(os.path.join(os.path.dirname(src), path_part))
    else:
        dest = src
    if not os.path.abspath(dest).startswith(os.path.abspath(root) + os.sep) and os.path.abspath(dest) != os.path.abspath(root):
        return f"points outside the repo: {target}"
    if not os.path.exists(dest):
        return f"missing file: {target}"
    if frag:
        if os.path.isdir(dest):
            return f"anchor on a folder: {target}"
        if not dest.lower().endswith(".md"):
            return None  # line anchors in code files (#L10) are not checkable offline
        if unquote(frag).lower() not in anchors(dest):
            return f"missing anchor #{frag} in {os.path.relpath(dest, root)}"
    return None


def run(root: str, show_external: bool = False) -> tuple[int, list[str], list[str]]:
    root = os.path.abspath(root)
    errors, external = [], []
    checked = 0
    for md in markdown_files(root):
        rel = os.path.relpath(md, root)
        for n, line in markdown_lines(md):
            targets = LINK.findall(line)
            ref = REF_DEF.match(line)
            if ref:
                targets.append(ref.group(1))
            for target in targets:
                checked += 1
                if re.match(r"^(https?|mailto):", target, re.I):
                    external.append(f"{rel}:{n}: {target}")
                    continue
                err = check_target(md, target, root)
                if err:
                    errors.append(f"{rel}:{n}: {err}")
    return checked, errors, external


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", nargs="?", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--external", action="store_true", help="list external links (not fetched)")
    args = ap.parse_args(argv)
    checked, errors, external = run(args.root, args.external)
    if args.external:
        print("\n".join(external))
    for e in errors:
        print(f"BROKEN {e}")
    print(f"{checked} links checked, {len(external)} external (not fetched), {len(errors)} broken")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
