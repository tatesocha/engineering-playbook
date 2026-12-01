import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import check_links  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class SlugTests(unittest.TestCase):
    def test_github_slugs(self):
        self.assertEqual(check_links.slugify("Quality before and after a release"), "quality-before-and-after-a-release")
        self.assertEqual(check_links.slugify("Phase 4: The gate"), "phase-4-the-gate")
        self.assertEqual(check_links.slugify("`map_surface.py` usage"), "map_surfacepy-usage")
        self.assertEqual(check_links.slugify("Two lessons, from the same week"), "two-lessons-from-the-same-week")


class RunTests(unittest.TestCase):
    def setUp(self):
        check_links._anchor_cache.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_good_links_pass(self):
        write(self.root, "a.md", "# A\n\n## Part one\n\n## Part one\n\nSee [b](sub/b.md#b-title) and [self](#part-one-1) and [dir](sub/).\n")
        write(self.root, "sub/b.md", "# B title\n\n[back](../a.md#part-one)\n[ext](https://example.com)\n")
        checked, errors, external = check_links.run(self.root)
        self.assertEqual(errors, [])
        self.assertEqual(len(external), 1)
        self.assertEqual(checked, 5)

    def test_broken_file_and_anchor_fail(self):
        write(self.root, "a.md", "[gone](missing.md) [bad](b.md#nope) [up](../../etc/passwd)\n")
        write(self.root, "b.md", "# Real\n")
        _, errors, _ = check_links.run(self.root)
        self.assertEqual(len(errors), 3)
        self.assertTrue(any("missing file" in e for e in errors))
        self.assertTrue(any("missing anchor #nope" in e for e in errors))
        self.assertTrue(any("outside the repo" in e for e in errors))

    def test_code_is_ignored(self):
        write(self.root, "a.md", "```\n[x](missing.md)\n```\nInline `[y](missing.md)` too.\n")
        _, errors, _ = check_links.run(self.root)
        self.assertEqual(errors, [])

    def test_exit_code(self):
        write(self.root, "a.md", "[gone](missing.md)\n")
        script = os.path.join(ROOT, "scripts", "check_links.py")
        res = subprocess.run([sys.executable, "-I", script, self.root], capture_output=True, text=True)
        self.assertEqual(res.returncode, 1)
        self.assertIn("1 broken", res.stdout)


class RepoTests(unittest.TestCase):
    def test_this_repo_has_no_broken_links(self):
        check_links._anchor_cache.clear()
        _, errors, _ = check_links.run(ROOT)
        self.assertEqual(errors, [], "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
