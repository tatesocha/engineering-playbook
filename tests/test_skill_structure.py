import json
import os
import re
import sys
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SKILL_DIR = os.path.join(ROOT, "skills", "bug-hunt")
sys.path.insert(0, os.path.join(SKILL_DIR, "scripts"))
import map_surface  # noqa: E402


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class SkillStructureTests(unittest.TestCase):
    def test_frontmatter(self):
        text = read(SKILL_DIR, "SKILL.md")
        m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
        self.assertIsNotNone(m, "SKILL.md needs YAML frontmatter")
        fields = dict(line.split(":", 1) for line in m.group(1).splitlines() if ":" in line)
        self.assertEqual(fields["name"].strip(), "bug-hunt")
        self.assertGreater(len(fields["description"].strip()), 50)

    def test_every_class_has_a_checklist_and_a_table_row(self):
        skill = read(SKILL_DIR, "SKILL.md")
        classes = {r.bug_class for r in map_surface.RULES}
        for cls in classes:
            path = os.path.join(SKILL_DIR, "classes", f"{cls}.md")
            self.assertTrue(os.path.isfile(path), f"missing checklist for class {cls}")
            self.assertIn(f"[classes/{cls}.md](classes/{cls}.md)", skill, f"no SKILL.md row for {cls}")

    def test_no_orphan_checklists(self):
        classes = {r.bug_class for r in map_surface.RULES}
        files = {f[:-3] for f in os.listdir(os.path.join(SKILL_DIR, "classes")) if f.endswith(".md")}
        self.assertEqual(files - classes, set(), "checklist with no rule emitting its class")

    def test_checklists_have_required_sections(self):
        for name in os.listdir(os.path.join(SKILL_DIR, "classes")):
            text = read(SKILL_DIR, "classes", name)
            for heading in ("## Check", "## Search starts", "## True positive looks like",
                            "## Common false positive", "## Fix and test"):
                self.assertIn(heading, text, f"{name} lacks {heading}")

    def test_rule_ids_unique(self):
        ids = [r.rule_id for r in map_surface.RULES]
        self.assertEqual(len(ids), len(set(ids)))

    def test_plugin_manifests(self):
        plugin = json.loads(read(ROOT, ".claude-plugin", "plugin.json"))
        market = json.loads(read(ROOT, ".claude-plugin", "marketplace.json"))
        self.assertEqual(plugin["name"], "engineering-playbook")
        names = [p["name"] for p in market["plugins"]]
        self.assertIn(plugin["name"], names)
        entry = next(p for p in market["plugins"] if p["name"] == plugin["name"])
        self.assertEqual(entry["source"], "./")
        self.assertEqual(entry["version"], plugin["version"])

    def test_license(self):
        self.assertTrue(read(ROOT, "LICENSE").startswith("MIT License"))
        self.assertEqual(json.loads(read(ROOT, ".claude-plugin", "plugin.json"))["license"], "MIT")

    def test_changelog_matches_version(self):
        plugin = json.loads(read(ROOT, ".claude-plugin", "plugin.json"))
        top = re.search(r"^## (\d+\.\d+\.\d+)", read(ROOT, "CHANGELOG.md"), re.M)
        self.assertIsNotNone(top)
        self.assertEqual(top.group(1), plugin["version"])

    def test_no_instruction_file_in_templates(self):
        # A CLAUDE.md in a subfolder is loaded as instructions for that folder.
        self.assertFalse(os.path.exists(os.path.join(ROOT, "templates", "CLAUDE.md")))

    def test_credit_present(self):
        skill = read(SKILL_DIR, "SKILL.md")
        for source in ("github.com/elementalsouls/Claude-BugHunter",
                       "github.com/Armur-Ai/Pentest-Swarm-AI",
                       "github.com/ack3-ai/swarm"):
            self.assertIn(source, skill)

    def test_proof_has_attack_control_and_verdict(self):
        # The gate, the template and the live check must agree on the proof shape and the verdicts.
        skill = read(SKILL_DIR, "SKILL.md")
        template = read(SKILL_DIR, "report-template.md")
        for verdict in ("proven", "disproven", "inconclusive", "not run"):
            self.assertIn(verdict, skill)
            self.assertIn(verdict, template)
        proof = [l for l in template.splitlines() if l.startswith("- **Proof:**")]
        self.assertEqual(len(proof), 1)
        self.assertIn("attack:", proof[0])
        self.assertIn("control:", proof[0])
        # Each side carries its own right result, because a working check refuses the
        # attack and serves the control: the two right results differ.
        self.assertEqual(proof[0].count("(should:"), 2)
        self.assertIn("Inconclusive is never a verdict of safe", skill)

    def test_verdict_table_reads_the_control_first(self):
        # The verdict table in gate question 6: a verdict about the attack is only
        # readable when the control got what it should.
        lines = read(SKILL_DIR, "SKILL.md").splitlines()
        start = next(i for i, l in enumerate(lines) if l.strip() == "| Control | Attack | Verdict |")
        rows = []
        for line in lines[start + 2:]:
            if not line.strip().startswith("|"):
                break
            rows.append([c.strip() for c in line.strip().strip("|").split("|")])
        self.assertGreaterEqual(len(rows), 3)
        self.assertEqual({r[2] for r in rows}, {"proven", "disproven", "inconclusive"})
        good_control = "gets what it should"
        for control, attack, verdict in rows:
            if control != good_control:
                self.assertEqual(verdict, "inconclusive", control)
        proven = [r for r in rows if r[2] == "proven"]
        disproven = [r for r in rows if r[2] == "disproven"]
        self.assertEqual(len(proven), 1)
        self.assertEqual(len(disproven), 1)
        self.assertEqual(proven[0][0], good_control)
        self.assertIn("wrong", proven[0][1])
        self.assertEqual(disproven[0][0], good_control)
        self.assertTrue("refused" in disproven[0][1] or "no effect" in disproven[0][1])
        self.assertTrue(any("could not run" in r[0] for r in rows if r[2] == "inconclusive"))

    def test_hunt_stays_read_only_beside_the_live_check(self):
        skill = read(SKILL_DIR, "SKILL.md")
        self.assertIn("The hunt sends no request to any running service.", skill)
        live = skill.split("### Phase 8 (optional): Live check on a test copy")[1].split("Fixing is separate work.")[0]
        for rule in ("never production", "Fake data only", "fixed list of hosts", "request limit"):
            self.assertIn(rule, live)


if __name__ == "__main__":
    unittest.main()
