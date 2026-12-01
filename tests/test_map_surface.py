import json
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCRIPT = os.path.join(ROOT, "skills", "bug-hunt", "scripts", "map_surface.py")
sys.path.insert(0, os.path.dirname(SCRIPT))
import map_surface  # noqa: E402

FAKE_KEY = "sk_live_" + "A1b2C3d4E5f6G7h8I9j0"  # assembled so this file holds no literal key


def git(repo, *args):
    subprocess.run(["git", "-C", repo, *args], check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.com",
                        "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.com"})


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class MapSurfaceTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        git(self.repo, "init", "-q", "-b", "main")
        write(self.repo, "package.json", json.dumps({"dependencies": {"next": "15.0.0", "stripe": "17.0.0"}}))
        write(self.repo, "app/api/items/[id]/route.ts",
              "import { createClient } from '@supabase/supabase-js'\n"
              "const admin = createClient(url, process.env.SUPABASE_SERVICE_ROLE_KEY!)\n"
              "export async function GET(req) { return fetch(req.nextUrl.searchParams.get('u')) }\n")
        write(self.repo, "lib/config.ts", f"export const key = '{FAKE_KEY}'\n")
        write(self.repo, ".github/workflows/ci.yml",
              "on: pull_request_target\njobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n"
              "      - uses: some-org/changed-files@v45\n"
              "      - uses: other-org/pinned@0123456789abcdef0123456789abcdef01234567\n"
              "      - run: echo \"${{ github.event.pull_request.title }}\"\n"
              "        env:\n          TITLE: ${{ github.event.pull_request.title }}\n")
        write(self.repo, "supabase/migrations/001.sql",
              "alter table notes disable row level security;\ncreate policy p on notes using (true);\n")
        write(self.repo, "tests/test_x.py", "import subprocess\nsubprocess.run('ls', shell=True)\n")
        write(self.repo, "node_modules/x/index.js", "eval('1')\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "base")

    def tearDown(self):
        self.tmp.cleanup()

    def test_full_map(self):
        m = map_surface.build(self.repo, None)
        self.assertEqual(m["mode"], "full")
        self.assertEqual(len(m["head"]), 40)
        self.assertIn("Next.js", m["stack"])
        self.assertIn("Stripe", m["stack"])
        self.assertIn("GitHub Actions", m["stack"])
        self.assertIn("next-route-handler", m["entry_points"])
        self.assertIn("sql-migration", m["entry_points"])
        for rule in ("supabase-service-role", "outbound-fetch", "secret-literal", "gha-pull-request-target",
                     "gha-expression-in-run", "gha-unpinned-action", "rls-disabled", "rls-policy-true"):
            self.assertIn(rule, m["signals"], rule)
            self.assertGreater(m["signals"][rule]["count"], 0, rule)

    def test_pinning_rule_ignores_first_party_and_sha(self):
        m = map_surface.build(self.repo, None)
        self.assertEqual(m["signals"]["gha-unpinned-action"]["locations"], [".github/workflows/ci.yml:6"])
        self.assertEqual(m["signals"]["gha-expression-in-run"]["locations"], [".github/workflows/ci.yml:8"])  # env line skipped

    def test_workflow_rules_only_in_workflows_and_context_rules_do_not_rank(self):
        write(self.repo, "config/other.yml", "on: pull_request_target\n")
        write(self.repo, "web/form.js", "const t = turnstile.render('#x')\nexec('x')\n/a/.exec(s)\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "more")
        m = map_surface.build(self.repo, None)
        self.assertEqual(m["signals"]["gha-pull-request-target"]["locations"], [".github/workflows/ci.yml:1"])
        self.assertIn("bot-check", m["signals"])
        self.assertNotIn("abuse", m["classes"])  # a bot check alone is context, not a lead
        self.assertEqual(m["signals"]["dynamic-eval"]["locations"], ["web/form.js:2"])  # RegExp.exec is not eval

    def test_message_send_ranks_under_abuse(self):
        write(self.repo, "functions/api/guide.js", "await fetch('https://api.resend.com/emails', { method: 'POST' })\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "mail")
        m = map_surface.build(self.repo, None)
        self.assertIn("abuse", m["classes"])

    def test_tests_counted_apart_and_vendored_skipped(self):
        m = map_surface.build(self.repo, None)
        shell = m["signals"]["shell-exec"]
        self.assertEqual(shell["count"], 0)
        self.assertEqual(shell["test_count"], 1)
        self.assertNotIn("injection", m["classes"])  # only test hits, so no class to hunt
        self.assertNotIn("dynamic-eval", m["signals"])  # node_modules skipped

    def test_never_prints_secret_values(self):
        for args in ([self.repo], [self.repo, "--json"]):
            out = subprocess.run([sys.executable, "-I", SCRIPT, *args], capture_output=True, text=True, check=True).stdout
            self.assertNotIn(FAKE_KEY, out)
            self.assertNotIn(FAKE_KEY[8:], out)
            self.assertIn("lib/config.ts:1", out)

    def test_diff_mode_only_changed_files(self):
        git(self.repo, "checkout", "-q", "-b", "feature")
        write(self.repo, "functions/api/hook.js", "export async function onRequest(ctx) { const b = await ctx.request.json() } // webhook\n")
        git(self.repo, "add", "-A")
        git(self.repo, "commit", "-q", "-m", "add hook")
        m = map_surface.build(self.repo, "main")
        self.assertEqual(m["files_in_scope"], 1)
        self.assertEqual(m["mode"], "diff since main")
        self.assertIn("cloudflare-pages-function", m["entry_points"])
        self.assertIn("webhook-handler", m["signals"])
        self.assertNotIn("secret-literal", m["signals"])
        self.assertIn("Next.js", m["stack"])  # stack still comes from the whole repo

    def test_unsafe_ref_refused(self):
        with self.assertRaises(SystemExit):
            map_surface.build(self.repo, "--output=/tmp/x")
        with self.assertRaises(SystemExit):
            map_surface.build(self.repo, "main;rm -rf /")

    def test_exclude(self):
        m = map_surface.build(self.repo, None, ["lib/*"])
        self.assertNotIn("secret-literal", m["signals"])

    def test_size_buckets(self):
        self.assertEqual(map_surface.size_bucket(19), "SMALL")
        self.assertEqual(map_surface.size_bucket(20), "MEDIUM")
        self.assertEqual(map_surface.size_bucket(199), "MEDIUM")
        self.assertEqual(map_surface.size_bucket(200), "LARGE")

    def test_not_a_git_repo_still_maps(self):
        with tempfile.TemporaryDirectory() as plain:
            write(plain, "x.py", "import os\nos.system('ls')\n")
            m = map_surface.build(plain, None)
            self.assertIsNone(m["head"])
            self.assertIn("shell-exec", m["signals"])

    def test_symlink_not_followed(self):
        with tempfile.TemporaryDirectory() as outside:
            write(outside, "secret.txt", FAKE_KEY + "\n")
            os.symlink(os.path.join(outside, "secret.txt"), os.path.join(self.repo, "link.txt"))
            git(self.repo, "add", "link.txt")
            m = map_surface.build(self.repo, None)
            locs = m["signals"]["secret-literal"]["locations"]
            self.assertFalse(any(l.startswith("link.txt") for l in locs))


if __name__ == "__main__":
    unittest.main()
