#!/usr/bin/env python3
"""Look up known advisories for a repository's locked dependencies.

Standard library only. Reads lockfiles; never installs, builds, or runs anything
from the target. The only data that leaves the machine is package names and
versions, sent to the public registries' own advisory services:

  npm:  POST https://registry.npmjs.org/-/npm/v1/security/advisories/bulk
  PyPI: GET  https://pypi.org/pypi/<name>/<version>/json   (its "vulnerabilities" list)

Lockfiles read: package-lock.json, npm-shrinkwrap.json, pnpm-lock.yaml, yarn.lock,
requirements*.txt (== pins only), Pipfile.lock, poetry.lock, uv.lock.

An advisory is a lead, not a finding: it becomes a finding only when the vulnerable
function is reachable from an entry point (bug-hunt gate question 1).

Usage:
  python3 dep_audit.py /path/to/repo              # markdown
  python3 dep_audit.py /path/to/repo --json
  python3 dep_audit.py /path/to/repo --offline    # list what would be sent, send nothing
"""

from __future__ import annotations

import argparse
import fnmatch
import json
import os
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict

NPM_BULK = "https://registry.npmjs.org/-/npm/v1/security/advisories/bulk"
PYPI_JSON = "https://pypi.org/pypi/{name}/{version}/json"
TIMEOUT = 20
NPM_CHUNK = 200
SKIP_DIRS = {"node_modules", ".git", "vendor", ".venv", "venv", "dist", "build"}
LOCKFILES = ("package-lock.json", "npm-shrinkwrap.json", "pnpm-lock.yaml", "yarn.lock", "Pipfile.lock",
             "poetry.lock", "uv.lock")
REQ_GLOB = "requirements*.txt"


# ---------- lockfile parsing ----------

def parse_package_lock(text: str) -> set[tuple[str, str]]:
    data = json.loads(text)
    out = set()
    for path, meta in (data.get("packages") or {}).items():
        if not path or not isinstance(meta, dict) or meta.get("link"):
            continue
        name = meta.get("name") or path.rsplit("node_modules/", 1)[-1]
        if meta.get("version") and name:
            out.add((name, meta["version"]))

    def walk(deps):
        for name, meta in (deps or {}).items():
            if isinstance(meta, dict):
                if meta.get("version") and not str(meta["version"]).startswith(("file:", "link:", "git")):
                    out.add((name, meta["version"]))
                walk(meta.get("dependencies"))
    if not out:
        walk(data.get("dependencies"))
    return out


_PNPM = re.compile(r"^\s{2}['\"]?/?((?:@[^@/\s'\"]+/)?[^@/\s'\"(]+)@(\d[^:\s('\"]*)", re.M)


def parse_pnpm_lock(text: str) -> set[tuple[str, str]]:
    m = re.search(r"^packages:\s*$", text, re.M)
    section = text[m.end():] if m else text
    end = re.search(r"^\S", section, re.M)
    section = section[:end.start()] if end else section
    return {(n, v) for n, v in _PNPM.findall(section)}


def parse_yarn_lock(text: str) -> set[tuple[str, str]]:
    out = set()
    name = None
    for line in text.splitlines():
        if line and not line.startswith((" ", "#")):
            first = line.strip().rstrip(":").split(",")[0].strip().strip('"')
            at = first.rfind("@")
            name = first[:at] if at > 0 else None
            if name and "@npm:" in first:
                name = first.split("@npm:")[0]
        else:
            m = re.match(r'^\s+version:?\s+"?([^"\s]+)"?', line)
            if m and name:
                out.add((name, m.group(1)))
                name = None
    return out


def parse_requirements(text: str) -> set[tuple[str, str]]:
    out = set()
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        m = re.match(r"^([A-Za-z0-9][A-Za-z0-9._\-]*)(\[[^\]]*\])?\s*==\s*([A-Za-z0-9.!+_\-]+)", line)
        if m:
            out.add((m.group(1).lower(), m.group(3)))
    return out


def parse_pipfile_lock(text: str) -> set[tuple[str, str]]:
    data = json.loads(text)
    out = set()
    for section in ("default", "develop"):
        for name, meta in (data.get(section) or {}).items():
            v = (meta or {}).get("version", "")
            if v.startswith("=="):
                out.add((name.lower(), v[2:]))
    return out


def parse_toml_packages(text: str) -> set[tuple[str, str]]:
    """poetry.lock and uv.lock: [[package]] blocks with name and version."""
    out = set()
    for block in re.split(r"^\[\[package\]\]\s*$", text, flags=re.M)[1:]:
        n = re.search(r'^name\s*=\s*"([^"]+)"', block, re.M)
        v = re.search(r'^version\s*=\s*"([^"]+)"', block, re.M)
        src = re.search(r'^source\s*=\s*\{[^}]*(editable|virtual|directory|path)\s*=', block, re.M)
        if n and v and not src:
            out.add((n.group(1).lower(), v.group(1)))
    return out


PARSERS = {
    "package-lock.json": ("npm", parse_package_lock), "npm-shrinkwrap.json": ("npm", parse_package_lock),
    "pnpm-lock.yaml": ("npm", parse_pnpm_lock), "yarn.lock": ("npm", parse_yarn_lock),
    "Pipfile.lock": ("PyPI", parse_pipfile_lock), "poetry.lock": ("PyPI", parse_toml_packages),
    "uv.lock": ("PyPI", parse_toml_packages),
}


def find_lockfiles(repo: str) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, check=True)
        files = [p for p in out.stdout.decode("utf-8", "replace").split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = []
        for root, dirs, names in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            files += [os.path.relpath(os.path.join(root, n), repo) for n in names]
    keep = []
    for p in files:
        parts = p.split("/")
        if any(d in SKIP_DIRS for d in parts[:-1]):
            continue
        if parts[-1] in PARSERS or fnmatch.fnmatch(parts[-1], REQ_GLOB):
            keep.append(p)
    return sorted(keep)


def collect(repo: str) -> dict[str, dict[tuple[str, str], list[str]]]:
    """{ecosystem: {(name, version): [lockfile paths]}}"""
    found: dict[str, dict[tuple[str, str], list[str]]] = defaultdict(lambda: defaultdict(list))
    for rel in find_lockfiles(repo):
        full = os.path.join(repo, rel)
        if os.path.islink(full) or not os.path.isfile(full):
            continue
        name = rel.rsplit("/", 1)[-1]
        eco, parser = PARSERS.get(name, ("PyPI", parse_requirements))
        try:
            with open(full, encoding="utf-8", errors="replace") as fh:
                pkgs = parser(fh.read())
        except (ValueError, json.JSONDecodeError):
            continue
        for pkg in pkgs:
            found[eco][pkg].append(rel)
    return found


# ---------- version ranges (npm advisory syntax) ----------

def _ver(v: str) -> tuple:
    v = v.strip().lstrip("v=")
    core, _, pre = v.partition("-")
    core = core.split("+")[0]
    nums = []
    for part in core.split("."):
        m = re.match(r"\d+", part)
        nums.append(int(m.group()) if m else 0)
    while len(nums) < 3:
        nums.append(0)
    return (*nums[:3], 0 if pre else 1)  # a prerelease sorts before its release


def in_range(version: str, spec: str) -> bool:
    """True if version satisfies an npm advisory range such as '>=1.0.0 <1.2.6 || <0.5.0'."""
    v = _ver(version)
    for clause in spec.split("||"):
        clause = clause.strip()
        if clause in ("", "*"):
            return True
        ok = True
        for op, target in re.findall(r"(<=|>=|<|>|=)?\s*([0-9][0-9A-Za-z.\-+]*)", clause):
            t = _ver(target)
            if (op == "<" and not v < t) or (op == "<=" and not v <= t) or (op == ">" and not v > t) or \
               (op == ">=" and not v >= t) or (op in ("", "=") and v[:3] != t[:3]):
                ok = False
                break
        if ok:
            return True
    return False


# ---------- registry lookups ----------

def _post_json(url: str, body: dict) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": "bug-hunt-dep-audit"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        return json.loads(resp.read() or b"{}")


def _get_json(url: str) -> dict | None:
    req = urllib.request.Request(url, headers={"User-Agent": "bug-hunt-dep-audit"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return json.loads(resp.read() or b"{}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        raise


def npm_advisories(pkgs, post=_post_json) -> list[dict]:
    by_name: dict[str, set[str]] = defaultdict(set)
    for name, version in pkgs:
        by_name[name].add(version)
    names = sorted(by_name)
    out = []
    for i in range(0, len(names), NPM_CHUNK):
        chunk = {n: sorted(by_name[n]) for n in names[i:i + NPM_CHUNK]}
        result = post(NPM_BULK, chunk)
        for name, advisories in (result or {}).items():
            for adv in advisories or []:
                spec = adv.get("vulnerable_versions") or ""
                for version in chunk.get(name, []):
                    if in_range(version, spec):
                        out.append({"ecosystem": "npm", "package": name, "version": version,
                                    "id": adv.get("url", "").rsplit("/", 1)[-1] or str(adv.get("id")),
                                    "severity": adv.get("severity") or "unknown",
                                    "summary": adv.get("title") or "", "affected": spec, "fixed_in": []})
    return out


def pypi_advisories(pkgs, get=_get_json) -> list[dict]:
    out = []
    for name, version in sorted(pkgs):
        data = get(PYPI_JSON.format(name=urllib.parse.quote(name), version=urllib.parse.quote(version)))
        seen: set[str] = set()
        for vuln in (data or {}).get("vulnerabilities") or []:
            ids = {vuln.get("id", "")} | set(vuln.get("aliases") or [])
            if vuln.get("withdrawn") or ids & seen:  # PYSEC and GHSA entries for one issue are aliases
                continue
            seen |= ids
            out.append({"ecosystem": "PyPI", "package": name, "version": version, "id": vuln.get("id", ""),
                        "severity": "see advisory", "summary": (vuln.get("summary") or vuln.get("details") or "")[:140],
                        "affected": "", "fixed_in": vuln.get("fixed_in") or []})
    return out


def audit(repo: str, offline: bool = False, post=_post_json, get=_get_json) -> dict:
    repo = os.path.abspath(repo)
    if not os.path.isdir(repo):
        raise SystemExit(f"not a directory: {repo}")
    found = collect(repo)
    result = {"repo": os.path.basename(repo), "lockfiles": find_lockfiles(repo), "packages": {}, "advisories": [],
              "errors": [], "offline": offline}
    for eco, pkgs in found.items():
        result["packages"][eco] = len(pkgs)
    if offline:
        return result
    lookups = {"npm": lambda p: npm_advisories(p, post), "PyPI": lambda p: pypi_advisories(p, get)}
    for eco, pkgs in found.items():
        try:
            for adv in lookups[eco](list(pkgs)):
                adv["lockfiles"] = sorted(set(pkgs[(adv["package"], adv["version"])]))
                result["advisories"].append(adv)
        except (urllib.error.URLError, OSError, ValueError) as e:
            result["errors"].append(f"{eco}: lookup failed ({type(e).__name__}); these packages were not checked")
    order = {"critical": 0, "high": 1, "moderate": 2, "medium": 2, "low": 3}
    result["advisories"].sort(key=lambda a: (order.get(a["severity"], 4), a["package"], a["version"]))
    return result


def to_markdown(r: dict) -> str:
    lines = [f"# Dependency advisories: {r['repo']}", "",
             f"- Lockfiles: {', '.join(f'`{p}`' for p in r['lockfiles']) or 'none found'}",
             f"- Packages: {', '.join(f'{k} {v}' for k, v in r['packages'].items()) or 'none'}"]
    if r["offline"]:
        lines += ["- Offline: nothing was sent." + (" These names and versions would go to the npm and PyPI advisory services."
                                                  if r["packages"] else ""), ""]
        return "\n".join(lines) + "\n"
    for e in r["errors"]:
        lines.append(f"- **Not checked:** {e}")
    lines += ["", "Leads, not findings: report one only when the vulnerable code is reachable.", ""]
    if not r["advisories"]:
        lines.append("No known advisories for the locked versions.")
    else:
        lines += ["| Severity | Package | Version | Advisory | Fixed in, or affected range | Lockfile |",
                  "|---|---|---|---|---|---|"]
        for a in r["advisories"]:
            fixed = ", ".join(a["fixed_in"]) or (f"affected `{a['affected']}`" if a["affected"] else "see advisory")
            lines.append(f"| {a['severity']} | {a['package']} | {a['version']} | {a['id']} | {fixed} | "
                         f"{', '.join(a['lockfiles'])} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--offline", action="store_true", help="parse lockfiles only; send nothing")
    args = ap.parse_args(argv)
    r = audit(args.repo, args.offline)
    sys.stdout.write(json.dumps(r, indent=2) + "\n" if args.json else to_markdown(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
