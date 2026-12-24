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
import html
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
HEADING = re.compile(r"^ {0,3}(#{1,6})(?:[ \t]+(.*?))?[ \t]*$")
CLOSING_HASHES = re.compile(r"(?:^|[ \t]+)#+[ \t]*$")
SETEXT = re.compile(r"^ {0,3}(=+|-+)[ \t]*$")
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`)(.+?)(?<!`)\1(?!`)", re.S)
ESCAPED = re.compile(r"\\([!-/:-@\[-`{-~])")
EMPHASIS_UNDERSCORE = re.compile(r"(?<![^\W_])(_+)(?=[^\s_])(.+?)(?<=[^\s_])\1(?![^\W_])")
HTML_ANCHOR = re.compile(r"<a\s+[^>]*(?:name|id)=\"([^\"]+)\"", re.I)


def _inline_text(md: str) -> str:
    """Rendered text of inline Markdown outside code spans, the way GitHub reads a heading."""
    kept: list[str] = []

    def protect(m: re.Match) -> str:  # a backslash escape is a literal character
        kept.append(m.group(1))
        return f"\ue000{len(kept) - 1}\ue001"

    md = ESCAPED.sub(protect, md)
    md = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", md)  # images add no text
    md = re.sub(r"\[([^\]]*)\](?:\([^)]*\)|\[[^\]]*\])", r"\1", md)  # links keep their text
    md = re.sub(r"<((?:https?|mailto):[^>\s]+)>", r"\1", md)  # autolinks keep the address
    md = re.sub(r"<[^>]+>", "", md)  # HTML tags go, their text stays
    while True:  # _emphasis_ and __strong__ lose their underscores; snake_case keeps them
        out = EMPHASIS_UNDERSCORE.sub(r"\2", md)
        if out == md:
            break
        md = out
    md = html.unescape(md)
    return re.sub("\ue000(\\d+)\ue001", lambda m: kept[int(m.group(1))], md)


def heading_text(md: str) -> str:
    """Text of a heading as GitHub renders it: code spans keep their content as written."""
    out, pos = [], 0
    for m in CODE_SPAN.finditer(md):
        out.append(_inline_text(md[pos:m.start()]))
        code = m.group(2).replace("\n", " ")
        if len(code) > 1 and code[0] == " " and code[-1] == " " and code.strip():
            code = code[1:-1]
        out.append(code)
        pos = m.end()
    out.append(_inline_text(md[pos:]))
    return "".join(out)


def slugify(text: str) -> str:
    """GitHub heading slug: rendered text, lowercase, drop punctuation except - and _, each space to -."""
    text = heading_text(text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def markdown_lines(path: str, keep_code: bool = False):
    """Yield (line_number, text) outside fenced code blocks.

    Inline code is removed so a link written as code is not checked, unless
    keep_code is set: heading anchors need the code text, since GitHub keeps it.
    """
    in_fence = False
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if FENCE.match(line):
                in_fence = not in_fence
                continue
            if not in_fence:
                line = line.rstrip("\n")
                yield n, line if keep_code else INLINE_CODE.sub("", line)


def heading_titles(path: str) -> list[str]:
    """Raw Markdown text of every heading in the file, ATX (# Title) and setext (Title then ===)."""
    return _titles(line for _, line in markdown_lines(path, keep_code=True))


def heading_titles_from_text(text: str) -> list[str]:
    """heading_titles for a string (fences are not handled here)."""
    return _titles(text.splitlines())


def _titles(lines) -> list[str]:
    titles: list[str] = []
    prev: str | None = None
    front_matter = None  # YAML front matter at the top renders as a table, not headings
    for n, line in enumerate(lines):
        if n == 0 and line.strip() == "---":
            front_matter = True
            continue
        if front_matter:
            front_matter = line.strip() not in ("---", "...")
            continue
        m = HEADING.match(line)
        if m:
            titles.append(CLOSING_HASHES.sub("", m.group(2) or "").strip())
            prev = None
            continue
        if prev and SETEXT.match(line) and not prev.lstrip().startswith((">", "-", "*", "+", "|")):
            titles.append(prev.strip())
            prev = None
            continue
        prev = line if line.strip() else None
    return titles


def unique_slugs(titles: list[str]) -> list[str]:
    """Slugs in order, with -1, -2 ... on repeats, skipping any suffix already taken (as GitHub does)."""
    taken: dict[str, int] = {}
    out = []
    for title in titles:
        base = slug = slugify(title)
        if slug in taken:
            n = taken[base]
            while True:
                n += 1
                slug = f"{base}-{n}"
                if slug not in taken:
                    break
            taken[base] = n
        taken.setdefault(slug, 0)
        out.append(slug)
    return out


_anchor_cache: dict[str, set[str]] = {}


def anchors(path: str) -> set[str]:
    if path in _anchor_cache:
        return _anchor_cache[path]
    found = set(unique_slugs(heading_titles(path)))
    for _, line in markdown_lines(path):  # an <a id> written as code is not an anchor
        found.update(HTML_ANCHOR.findall(line))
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
