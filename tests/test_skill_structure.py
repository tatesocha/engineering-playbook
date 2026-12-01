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
        self.assertIn("github.com/elementalsouls/Claude-BugHunter", read(SKILL_DIR, "SKILL.md"))


if __name__ == "__main__":
    unittest.main()
