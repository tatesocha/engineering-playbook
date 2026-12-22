"""The sample run: the map and dependency scripts on the made-up repo, held against the finished sample report.

The model-driven part of a bug hunt cannot run in CI. What can: the deterministic map must surface every
planted bug's location as a lead, and every file:line the sample report cites must exist and point at the
code it describes, so the example cannot drift from the code it is about.
"""
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKILL = os.path.join(ROOT, "skills", "bug-hunt")
SAMPLE = os.path.join(SKILL, "examples", "sample-app")
REPORT = os.path.join(SKILL, "examples", "sample-report.md")
sys.path.insert(0, os.path.join(SKILL, "scripts"))
import dep_audit  # noqa: E402
import map_surface  # noqa: E402

# Planted bug -> (rule the map must raise, location it must raise it at)
PLANTED = {
    "unsigned webhook": ("webhook-handler", "app/api/stripe/route.ts:3"),
    "service-role read": ("supabase-service-role", "lib/supabase.ts:3"),
    "ssrf": ("outbound-fetch", "app/api/preview/route.ts:6"),
    "workflow trigger": ("gha-pull-request-target", ".github/workflows/label.yml:2"),
    "workflow injection": ("gha-expression-in-run", ".github/workflows/label.yml:9"),
    "open modal endpoint": ("modal-endpoint", "modal_app.py:8"),
    "root container": ("docker-root-or-remote", "Dockerfile:5"),
}

# Locations the report relies on (in full or as a short `:N` after its file) and a token that must be on that line.
CITED_TOKENS = {
    "app/api/stripe/route.ts:5": "req.json()",
    "app/api/stripe/route.ts:7": "grantCredits",
    "lib/credits.ts:4": "add_credits",
    "app/api/notes/[id]/route.ts:6": "admin.from(\"notes\")",
    "lib/supabase.ts:3": "SERVICE_ROLE",
    "supabase/migrations/001_notes.sql:3": "create policy notes_owner",
    "app/api/preview/route.ts:6": "fetch(body.url",
    ".github/workflows/label.yml:2": "pull_request_target",
    ".github/workflows/label.yml:9": "github.event.pull_request.title",
    "package-lock.json:6": "node_modules/next",
    "package-lock.json:9": "node_modules/lodash",
    "modal_app.py:8": "fastapi_endpoint",
    "Dockerfile:5": "USER root",
    "app/api/notes/route.ts:6": "userClient(token)",
    "lib/session.ts:5": "getUser",
    "scripts/report.js:2": "lodash",
}


def line_at(rel, n):
    with open(os.path.join(SAMPLE, rel), encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    return lines[n - 1] if 0 < n <= len(lines) else None


class SampleRunTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.map = map_surface.build(SAMPLE, None)
        with open(REPORT, encoding="utf-8") as fh:
            cls.report = fh.read()

    def test_map_raises_every_planted_bug(self):
        for bug, (rule, loc) in PLANTED.items():
            self.assertIn(rule, self.map["signals"], bug)
            self.assertIn(loc, self.map["signals"][rule]["locations"], bug)

    def test_map_header_matches_report(self):
        self.assertIn(f"- Map: {self.map['files_in_scope']} files in scope, {self.map['size']}", self.report)
        for item in self.map["stack"]:
            if item != "Supabase client":
                self.assertIn(item, self.report.split("## Findings")[0])

    def test_cited_lines_exist_and_match(self):
        for loc, token in CITED_TOKENS.items():
            rel, n = loc.rsplit(":", 1)
            self.assertIn(rel, self.report, f"report should name {rel}")
            line = line_at(rel, int(n))
            self.assertIsNotNone(line, loc)
            self.assertIn(token, line, loc)

    def test_every_citation_in_the_report_resolves(self):
        for rel, start in re.findall(r"`([\w./\[\]\-]+\.(?:ts|js|py|sql|yml|json)|Dockerfile):(\d+)", self.report):
            self.assertIsNotNone(line_at(rel, int(start)), f"{rel}:{start} does not exist")

    def test_report_follows_template(self):
        for heading in ("## Findings", "## Dependency advisories", "## Retractions", "## Coverage", "## Next run"):
            self.assertIn(heading, self.report)
        counts = re.search(r"Result: (\d+) findings \((\d+) C, (\d+) H, (\d+) M, (\d+) L\), (\d+) retractions", self.report)
        self.assertIsNotNone(counts)
        total, c, h, m, low, retracted = map(int, counts.groups())
        sev = re.findall(r"^### \d+\. \[(Critical|High|Medium|Low)\]", self.report, re.M)
        self.assertEqual(len(sev), total)
        self.assertEqual([sev.count(x) for x in ("Critical", "High", "Medium", "Low")], [c, h, m, low])
        retractions = self.report.split("## Retractions")[1].split("## Coverage")[0]
        self.assertEqual(len(re.findall(r"^### ", retractions, re.M)), retracted)

    def test_every_proof_has_a_control_and_a_verdict(self):
        proofs = re.findall(r"^- \*\*Proof:\*\* (.+)$", self.report, re.M)
        self.assertGreater(len(proofs), 0)
        for line in proofs:
            self.assertIn("attack:", line)
            self.assertIn("control:", line)
            self.assertEqual(line.count("(should:"), 2, line)
            # The control is the harmless side: its result today is what it should be.
            control = line.split("control:", 1)[1]
            today, should = re.search(r"→ (.+?) \(should: (.+?)\)", control).groups()
            self.assertTrue(should == "the same" or should == today, line)
            self.assertRegex(line, r"Verdict: (not run|proven|disproven|inconclusive)")

    def test_dismissal_review_accounts_for_every_retraction(self):
        retracted = int(re.search(r"(\d+) retractions", self.report).group(1))
        m = re.search(r"Dismissal review: .*?(\d+) upheld, (\d+) narrowed, (\d+) overturned, (\d+) unresolved", self.report)
        self.assertIsNotNone(m)
        self.assertEqual(sum(map(int, m.groups())), retracted)
        self.assertRegex(self.report, r"- Passes: \d+; stopped by ")

    def test_dependency_scan_sees_the_lockfile(self):
        r = dep_audit.audit(SAMPLE, offline=True)
        self.assertEqual(r["lockfiles"], ["package-lock.json"])
        self.assertEqual(r["packages"], {"npm": 4})

    def test_sample_holds_no_secret_shaped_literal(self):
        self.assertNotIn("secret-literal", self.map["signals"])


if __name__ == "__main__":
    unittest.main()
