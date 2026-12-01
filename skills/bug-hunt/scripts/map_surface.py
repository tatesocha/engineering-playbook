#!/usr/bin/env python3
"""Map a repository's attack surface for the bug-hunt review.

Deterministic, read-only, standard library only. It never runs the target's
code, never touches the network, and never prints a matched line: output is
file:line plus a rule id, so a secret on a matched line cannot leak into the
report.

Usage:
  python3 map_surface.py /path/to/repo                 # full repo, markdown
  python3 map_surface.py /path/to/repo --since main    # diff mode: files changed since a ref
  python3 map_surface.py /path/to/repo --json          # machine-readable
"""

from __future__ import annotations

import argparse
import bisect
import fnmatch
import json
import os
import re
import subprocess
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass

MAX_FILE_BYTES = 1_000_000
MAX_HITS_PER_RULE = 50

# Size buckets for scoping a pass (file counts in scope).
SIZE_BUCKETS = ((20, "SMALL"), (200, "MEDIUM"))

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".next", ".expo",
             "__pycache__", ".venv", "venv", "coverage", ".turbo", "Pods"}
SKIP_GLOBS = ("*.lock", "package-lock.json", "pnpm-lock.yaml", "yarn.lock",
              "*.min.js", "*.map", "*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp",
              "*.ico", "*.pdf", "*.woff", "*.woff2", "*.ttf", "*.zip", "*.gz",
              "*.mp4", "*.mov", "*.svg")

LANG_BY_EXT = {
    ".ts": "TypeScript", ".tsx": "TypeScript", ".js": "JavaScript", ".jsx": "JavaScript",
    ".mjs": "JavaScript", ".cjs": "JavaScript", ".py": "Python", ".sql": "SQL",
    ".swift": "Swift", ".kt": "Kotlin", ".go": "Go", ".rb": "Ruby", ".rs": "Rust",
    ".sh": "Shell", ".yml": "YAML", ".yaml": "YAML", ".toml": "TOML",
}

# Dependency name -> stack label.
STACK_DEPS = {
    "next": "Next.js", "react-native": "React Native", "expo": "Expo",
    "@supabase/supabase-js": "Supabase client", "@supabase/ssr": "Supabase SSR",
    "stripe": "Stripe", "@anthropic-ai/sdk": "Anthropic SDK", "anthropic": "Anthropic SDK",
    "openai": "OpenAI SDK", "express": "Express", "hono": "Hono", "fastify": "Fastify",
    "wrangler": "Cloudflare Workers", "flask": "Flask", "django": "Django",
    "fastapi": "FastAPI", "requests": "requests", "httpx": "httpx",
    "jsonwebtoken": "jsonwebtoken", "jose": "jose", "modal": "Modal", "posthog-js": "PostHog",
    "@sentry/react-native": "Sentry", "@sentry/nextjs": "Sentry", "resend": "Resend",
}

PY_DEPS = {"flask": "Flask", "django": "Django", "fastapi": "FastAPI", "requests": "requests",
           "httpx": "httpx", "anthropic": "Anthropic SDK", "openai": "OpenAI SDK", "stripe": "Stripe",
           "pyjwt": "PyJWT", "sqlalchemy": "SQLAlchemy", "boto3": "AWS SDK", "supabase": "Supabase client",
           "modal": "Modal"}

# Entry points: path globs that receive untrusted input or run with privilege.
# Paths that hold tests, fixtures or deliberately vulnerable samples. Signals there are
# counted apart so they do not crowd out production code.
TEST_GLOBS = ("tests/*", "*/tests/*", "test/*", "*/test/*", "*__tests__/*", "*/test_*.py", "test_*.py",
              "*_test.py", "*_test.go", "*.test.*", "*.spec.*", "*fixtures/*", "*/testdata/*",
              "benchmark/cases/*", "examples/*", "e2e/*")

ENTRY_GLOBS = {
    "next-route-handler": ["*app/*route.ts", "*app/*route.js"],
    "next-pages-api": ["*pages/api/*"],
    "next-middleware": ["middleware.ts", "middleware.js", "src/middleware.ts", "src/middleware.js"],
    "supabase-edge-function": ["supabase/functions/*"],
    "cloudflare-pages-function": ["functions/*"],
    "cloudflare-worker-config": ["wrangler.toml", "*/wrangler.toml", "wrangler.json*", "*/wrangler.json*"],
    "fly-app-config": ["fly.toml", "*/fly.toml"],
    "sql-migration": ["*migrations/*.sql"],
    "github-workflow": [".github/workflows/*.yml", ".github/workflows/*.yaml"],
    "expo-app-config": ["app.json", "app.config.ts", "app.config.js", "eas.json"],
    "python-cli-entry": ["*__main__.py", "*cli.py"],
    "container": ["Dockerfile", "*/Dockerfile", "docker-compose*.yml"],
}


# Entry-point kinds that also name a platform.
ENTRY_STACK = {
    "next-route-handler": "Next.js", "next-pages-api": "Next.js", "next-middleware": "Next.js",
    "supabase-edge-function": "Supabase Edge Functions", "cloudflare-pages-function": "Cloudflare Pages Functions",
    "cloudflare-worker-config": "Cloudflare Workers", "github-workflow": "GitHub Actions",
    "expo-app-config": "Expo", "container": "Docker", "fly-app-config": "Fly.io",
}


@dataclass(frozen=True)
class Rule:
    rule_id: str
    pattern: re.Pattern
    bug_class: str
    note: str
    exts: tuple = ()      # empty = all text files
    paths: tuple = ()     # path globs the rule is limited to; empty = anywhere
    ranks: bool = True    # False: shown as context, not counted toward the class ranking


def _r(rule_id, regex, bug_class, note, exts=(), flags=0, paths=(), ranks=True):
    return Rule(rule_id, re.compile(regex, flags), bug_class, note, exts, paths, ranks)


WORKFLOWS = (".github/workflows/*",)


JS = (".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs")
PY = (".py",)
CODE = JS + PY + (".go", ".rb", ".swift", ".kt", ".rs", ".sh")
YML = (".yml", ".yaml")

RULES = [
    # authz
    _r("supabase-service-role", r"service_role|SUPABASE_SERVICE_ROLE", "authz",
       "service-role client bypasses RLS: every call must scope by the caller", CODE + (".toml", ".json")),
    _r("rls-disabled", r"disable\s+row\s+level\s+security", "authz",
       "RLS turned off on a table", (".sql",), re.I),
    _r("rls-policy-true", r"using\s*\(\s*true\s*\)|with\s+check\s*\(\s*true\s*\)", "authz",
       "policy that allows every row", (".sql",), re.I),
    _r("security-definer", r"security\s+definer", "authz",
       "function runs as its owner: check search_path and caller checks", (".sql",), re.I),
    _r("server-action", r"^\s*['\"]use server['\"]", "authz",
       "server action: callable directly, auth must be inside", JS, re.M),
    # authn
    _r("jwt-decode-unverified", r"jwt\.decode\(|verify\s*[:=]\s*False|ignoreExpiration|algorithms?\s*[:=]\s*\[?['\"]none",
       "authn", "token parsed without full verification", CODE, re.I),
    _r("session-or-cookie", r"set-cookie|cookies\(\)\.set|httpOnly|sameSite", "authn",
       "cookie/session handling", JS, re.I),
    # injection
    _r("shell-exec", r"child_process|\bexecSync\(|\bspawn\(|subprocess\.|os\.system\(|os\.popen\(|shell\s*=\s*True",
       "injection", "process execution", CODE),
    _r("dynamic-eval", r"\beval\(|new Function\(|(?<![.\w])exec\(", "injection", "dynamic code evaluation", JS + PY),
    _r("raw-sql", r"\.execute\(\s*f['\"]|\.raw\(|\.unsafe\(|sql\.raw|\$queryRawUnsafe|\.rpc\(", "injection",
       "raw or dynamic SQL / RPC", CODE),
    _r("html-injection", r"dangerouslySetInnerHTML|\.innerHTML\s*=|v-html|\|\s*safe\b|mark_safe\(", "injection",
       "raw HTML rendering", CODE + (".html",)),
    _r("unsafe-deserialize", r"pickle\.loads?\(|yaml\.load\((?![^)]*SafeLoader)|marshal\.loads", "injection",
       "unsafe deserialization", PY),
    _r("path-from-input",
       r"(path\.join|path\.resolve|os\.path\.join|readFile|open)\([^)\n]*(req\.|params|query|body|request\.|argv|user_input)|send_file\(|sendFile\(|res\.download\(",
       "injection", "file path built from request or argv input: check traversal", CODE),
    # ssrf / egress
    _r("outbound-fetch", r"\bfetch\(|axios\.|requests\.(get|post|put|request)\(|httpx\.|urllib\.request|urlopen\(",
       "ssrf", "outbound request: check who controls the URL", CODE),
    # secrets / config
    _r("public-env", r"NEXT_PUBLIC_[A-Z0-9_]+|EXPO_PUBLIC_[A-Z0-9_]+|VITE_[A-Z0-9_]+", "secrets",
       "variable shipped to the client bundle", CODE + (".json", ".toml", ".example")),
    _r("secret-literal",
       r"sk_live_[0-9A-Za-z]{8,}|sk-ant-[0-9A-Za-z\-_]{8,}|sk-[A-Za-z0-9]{32,}|AKIA[0-9A-Z]{16}|ghp_[0-9A-Za-z]{30,}|xox[baprs]-[0-9A-Za-z-]{10,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJhbGciOi[0-9A-Za-z_\-]{20,}\.[0-9A-Za-z_\-]{20,}",
       "secrets", "credential-shaped literal (value never printed)"),
    _r("cors-wildcard", r"Access-Control-Allow-Origin['\"]?\s*[:,]\s*['\"]\*|origin\s*:\s*['\"]\*['\"]|allow_origins\s*=\s*\[\s*['\"]\*",
       "secrets", "wildcard CORS", CODE, re.I),
    _r("debug-enabled", r"DEBUG\s*=\s*True|app\.run\([^)]*debug\s*=\s*True", "secrets", "debug mode on", PY),
    # webhooks / payments
    _r("webhook-handler", r"webhook", "webhooks", "webhook entry point: signature, replay, idempotency", CODE, re.I),
    _r("stripe-verify", r"constructEvent|construct_event|verifyHeader", "webhooks", "Stripe signature verification present", CODE),
    # abuse: public endpoints that send messages or spend money
    _r("message-send", r"api\.resend\.com|resend\.emails|@sendgrid/mail|api\.sendgrid\.com|postmark|api\.twilio\.com|twilio\(|nodemailer|send_mail\(|sendEmail\(",
       "abuse", "sends email or SMS: who can trigger it, to which recipient, how often", CODE),
    _r("bot-check", r"turnstile|recaptcha|hcaptcha|siteverify", "abuse",
       "bot check present: confirm it is switched on and fails closed", CODE + (".html",), re.I, ranks=False),
    # infra: containers and platform config
    _r("docker-root-or-remote", r"^\s*USER\s+root\b|^\s*ADD\s+https?://|curl[^\n|]*\|\s*(ba)?sh|wget[^\n|]*\|\s*(ba)?sh",
       "infra", "container runs as root or pipes a remote script into a shell", (), re.M | re.I,
       paths=("*Dockerfile*", "*.dockerfile")),
    _r("docker-secret-in-build", r"^\s*(ARG|ENV)\s+\w*(SECRET|TOKEN|PASSWORD|API_KEY|PRIVATE)\w*", "infra",
       "secret passed as a build arg or baked into the image", (), re.M | re.I, paths=("*Dockerfile*", "*.dockerfile")),
    _r("platform-plain-vars", r"^\s*\[(env|vars)\]", "infra",
       "plain config block: values here are visible in the repo and the dashboard, never secrets", (".toml", ".jsonc", ".json"),
       re.M, paths=("*fly.toml", "*wrangler.toml", "*wrangler.json*")),
    _r("fly-public-service", r"^\s*\[\[services\]\]|^\s*\[http_service\]|force_https\s*=\s*false", "infra",
       "public Fly service: check auth on every route, HTTPS forced, internal ports private", (".toml",), re.M,
       paths=("*fly.toml",)),
    _r("modal-endpoint", r"@(modal\.)?(web_endpoint|fastapi_endpoint|asgi_app|wsgi_app|web_server)\b|requires_proxy_auth", "infra",
       "public Modal endpoint: anyone with the URL can call it unless it checks auth or uses proxy auth", PY),
    _r("modal-secret", r"modal\.Secret\.from_(name|dict|dotenv)", "infra",
       "Modal secret wiring: from_dict and from_dotenv put values in code or files", PY),
    # llm / agents
    _r("llm-call", r"messages\.create\(|chat\.completions|responses\.create\(|generateText\(|streamText\(",
       "llm", "model call: what untrusted text reaches the prompt, what tools it can call", CODE),
    _r("llm-tools", r"\btools\s*[:=]\s*\[|tool_choice|function_call", "llm", "model tool use", CODE),
    # ci / supply chain
    _r("gha-pull-request-target", r"pull_request_target|workflow_run", "cicd",
       "privileged trigger: never check out or run PR code", YML, paths=WORKFLOWS),
    # Skips UPPER_CASE env assignments: passing a value through env is the fix, not the bug.
    _r("gha-expression-in-run", r"^(?!\s*[A-Z_][A-Z0-9_]*\s*:).*\$\{\{\s*github\.(event|head_ref)", "cicd",
       "untrusted context in a workflow expression", YML, re.M, paths=WORKFLOWS),
    _r("gha-unpinned-action", r"uses:\s*(?!actions/|github/|\./)[^@\s]+@(?![0-9a-f]{40}\b)[\w.\-/]+", "cicd",
       "third-party action pinned to a tag or branch, not a SHA", YML, paths=WORKFLOWS),
    _r("gha-pr-runs-own-workflow", r"^on:\s*(\[[^\]]*\bpull_request\b(?!_)|pull_request\b(?!_))|^\s{2}pull_request:\s*$", "cicd",
       "pull_request runs the PR's own copy of this workflow: a gate here can be edited by the PR it judges", YML, re.M,
       paths=WORKFLOWS),
    _r("gha-write-permissions", r"permissions:\s*write-all|contents:\s*write|id-token:\s*write", "cicd",
       "elevated workflow token", YML, paths=WORKFLOWS),
    _r("install-hook", r"\"(pre|post)install\"\s*:", "cicd", "package install hook", (".json",)),
    # concurrency / integrity
    _r("money-or-counter-write", r"\.upsert\(|UPDATE\s+\w+\s+SET|\b(balance|credits|quota|inventory|stock_count|seats)\b", "concurrency",
       "state change: check race, idempotency, double-spend", CODE + (".sql",), re.I),
    # fail-open / errors
    _r("swallowed-error", r"catch\s*\([^)]*\)\s*\{\s*\}|except\s*:\s*pass|except\s+Exception\s*:\s*pass|\.catch\(\(\)\s*=>\s*(\{\s*\}|null|undefined)\)",
       "errors", "error swallowed: check the path fails closed", CODE),
    # mobile
    _r("mobile-deeplink", r"Linking\.addEventListener|useURL\(|scheme\s*[:=]|expo-linking|universal link|associatedDomains",
       "mobile", "deep link entry point", JS + (".json",)),
    _r("mobile-insecure-storage", r"AsyncStorage\.setItem", "mobile",
       "plaintext on-device storage: tokens belong in SecureStore/Keychain", JS),
]


def git_files(repo: str) -> list[str]:
    try:
        out = subprocess.run(["git", "-C", repo, "ls-files", "-z", "--cached", "--others", "--exclude-standard"], capture_output=True, check=True)
        return [p for p in out.stdout.decode("utf-8", "replace").split("\0") if p]
    except (subprocess.CalledProcessError, FileNotFoundError):
        files = []
        for root, dirs, names in os.walk(repo):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for n in names:
                files.append(os.path.relpath(os.path.join(root, n), repo))
        return files


def git_head(repo: str) -> str | None:
    try:
        out = subprocess.run(["git", "-C", repo, "rev-parse", "HEAD"], capture_output=True, check=True, text=True)
        return out.stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def changed_since(repo: str, ref: str) -> list[str]:
    # Refuse anything that is not a plain ref name, so a ref cannot become a git option.
    if ref.startswith("-") or not re.fullmatch(r"[\w./~^@{}\-]+", ref):
        raise SystemExit(f"refusing unsafe ref: {ref!r}")
    out = subprocess.run(["git", "-C", repo, "diff", "--name-only", "--diff-filter=ACMR", f"{ref}...HEAD", "--"],
                         capture_output=True, text=True)
    if out.returncode != 0:
        raise SystemExit(f"git diff against {ref!r} failed: {out.stderr.strip()}")
    return [p for p in out.stdout.splitlines() if p]


def is_test_path(path: str) -> bool:
    return any(fnmatch.fnmatch(path, g) for g in TEST_GLOBS)


def skipped(path: str) -> bool:
    parts = path.split("/")
    if any(p in SKIP_DIRS for p in parts[:-1]):
        return True
    name = parts[-1]
    return any(fnmatch.fnmatch(name, g) for g in SKIP_GLOBS)


def read_text(repo: str, path: str) -> str | None:
    full = os.path.join(repo, path)
    try:
        if os.path.islink(full) or not os.path.isfile(full) or os.path.getsize(full) > MAX_FILE_BYTES:
            return None
        with open(full, "rb") as fh:
            data = fh.read()
    except OSError:
        return None
    if b"\0" in data[:8192]:
        return None
    return data.decode("utf-8", "replace")


def detect_stack(repo: str, files: list[str]) -> list[str]:
    found = set()
    for path in files:
        name = path.rsplit("/", 1)[-1]
        if name == "package.json" and not skipped(path):
            text = read_text(repo, path) or "{}"
            try:
                pkg = json.loads(text)
            except json.JSONDecodeError:
                continue
            deps = {**pkg.get("dependencies", {}), **pkg.get("devDependencies", {})}
            found.update(label for dep, label in STACK_DEPS.items() if dep in deps)
        elif name in ("requirements.txt", "pyproject.toml", "Pipfile"):
            text = (read_text(repo, path) or "").lower()
            for dep, label in PY_DEPS.items():
                # A dependency spec line: optional quote, the name, then a version, extra or end.
                if re.search(rf"^\s*[\"']?{re.escape(dep)}\s*([=<>~!\[;\"',]|$)", text, re.M):
                    found.add(label)
        elif name == "wrangler.toml":
            found.add("Cloudflare Workers")
        elif path.startswith("supabase/"):
            found.add("Supabase")
    return sorted(found)


def entry_points(files: list[str]) -> dict[str, list[str]]:
    out: dict[str, list[str]] = defaultdict(list)
    for path in files:
        for kind, globs in ENTRY_GLOBS.items():
            if any(fnmatch.fnmatch(path, g) for g in globs):
                out[kind].append(path)
    return {k: sorted(v) for k, v in sorted(out.items())}


def scan(repo: str, files: list[str]) -> dict[str, dict]:
    hits: dict[str, dict] = {}
    for path in files:
        if skipped(path):
            continue
        ext = os.path.splitext(path)[1].lower()
        text = None
        for rule in RULES:
            if rule.exts and ext not in rule.exts and not any(path.endswith(e) for e in rule.exts):
                continue
            if rule.paths and not any(fnmatch.fnmatch(path, g) for g in rule.paths):
                continue
            if text is None:
                text = read_text(repo, path)
                if text is None:
                    break
                newlines = [i for i, ch in enumerate(text) if ch == "\n"]
            seen_lines = set()
            for m in rule.pattern.finditer(text):
                line = bisect.bisect_left(newlines, m.start()) + 1
                if line in seen_lines:  # one signal per rule per line
                    continue
                seen_lines.add(line)
                entry = hits.setdefault(rule.rule_id, {"class": rule.bug_class, "note": rule.note, "ranks": rule.ranks,
                                                        "count": 0, "test_count": 0,
                                                        "locations": [], "test_locations": []})
                test = is_test_path(path)
                entry["test_count" if test else "count"] += 1
                bucket = entry["test_locations" if test else "locations"]
                loc = f"{path}:{line}"
                if len(bucket) < MAX_HITS_PER_RULE and loc not in bucket:
                    bucket.append(loc)
    return dict(sorted(hits.items()))


def size_bucket(n: int) -> str:
    for limit, label in SIZE_BUCKETS:
        if n < limit:
            return label
    return "LARGE"


def build(repo: str, since: str | None, exclude: list[str] | None = None) -> dict:
    repo = os.path.abspath(repo)
    if not os.path.isdir(repo):
        raise SystemExit(f"not a directory: {repo}")
    all_files = git_files(repo)
    in_scope = changed_since(repo, since) if since else all_files
    exclude = exclude or []
    in_scope = [p for p in in_scope if not skipped(p) and not any(fnmatch.fnmatch(p, g) for g in exclude)]
    langs = Counter(LANG_BY_EXT[os.path.splitext(p)[1].lower()] for p in in_scope
                    if os.path.splitext(p)[1].lower() in LANG_BY_EXT)
    hits = scan(repo, in_scope)
    prod_files = [p for p in all_files if not is_test_path(p) and not skipped(p)]
    classes = Counter()
    for h in hits.values():
        if h["count"] and h["ranks"]:
            classes[h["class"]] += h["count"]
    return {
        "repo": os.path.basename(repo),
        "head": git_head(repo),
        "mode": f"diff since {since}" if since else "full",
        "files_in_scope": len(in_scope),
        "size": size_bucket(len(in_scope)),
        "languages": dict(langs.most_common()),
        "stack": sorted(set(detect_stack(repo, prod_files)) |
                        {ENTRY_STACK[k] for k in entry_points(prod_files) if k in ENTRY_STACK}),
        "excluded": exclude,
        "entry_points": entry_points(in_scope),
        "classes": dict(classes.most_common()),
        "signals": hits,
    }


def to_markdown(m: dict) -> str:
    lines = [f"# Surface map: {m['repo']}", "",
             f"- Commit: `{m['head'] or 'not a git checkout'}`",
             f"- Mode: {m['mode']}",
             f"- Files in scope: {m['files_in_scope']} ({m['size']})",
             f"- Languages: {', '.join(f'{k} {v}' for k, v in m['languages'].items()) or 'none'}",
             f"- Stack: {', '.join(m['stack']) or 'not detected'}",
             f"- Excluded: {', '.join(m['excluded']) or 'none'}", ""]
    lines += ["## Entry points", ""]
    if not m["entry_points"]:
        lines.append("None matched.")
    for kind, paths in m["entry_points"].items():
        shown = ", ".join(f"`{p}`" for p in paths[:15])
        more = f" and {len(paths) - 15} more" if len(paths) > 15 else ""
        lines.append(f"- **{kind}** ({len(paths)}): {shown}{more}")
    lines += ["", "## Classes to hunt, by signal count outside tests", ""]
    if not m["classes"]:
        lines.append("No signals.")
    for cls, n in m["classes"].items():
        lines.append(f"- `{cls}`: {n} signals, checklist `classes/{cls}.md`")
    lines += ["", "## Signals", "", "Leads, not findings. Each location is a place to start reading.", ""]
    for rule_id, h in m["signals"].items():
        if not h["count"]:
            continue
        locs = ", ".join(h["locations"][:10])
        more = f" (+{h['count'] - 10} more)" if h["count"] > 10 else ""
        lines.append(f"- `{rule_id}` [{h['class']}] {h['note']}: {h['count']} at {locs}{more}")
    test_only = {k: h for k, h in m["signals"].items() if h["test_count"]}
    if test_only:
        lines += ["", "## Signals in tests and fixtures", "",
                  "Counted apart. Read them only when a test fixture ships or a test proves a guard.", ""]
        for rule_id, h in test_only.items():
            lines.append(f"- `{rule_id}`: {h['test_count']}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("repo")
    ap.add_argument("--since", help="git ref; map only files changed since it (diff mode)")
    ap.add_argument("--exclude", action="append", default=[], metavar="GLOB",
                    help="leave matching paths out of scope (repeatable)")
    ap.add_argument("--json", action="store_true", help="print JSON instead of markdown")
    args = ap.parse_args(argv)
    result = build(args.repo, args.since, args.exclude)
    sys.stdout.write(json.dumps(result, indent=2) + "\n" if args.json else to_markdown(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
