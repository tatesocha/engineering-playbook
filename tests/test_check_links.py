import os
import random
import re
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


FIXTURES = os.path.join(ROOT, "tests", "fixtures")


class HeadingAnchorTests(unittest.TestCase):
    """Bug found 2 December 2026: a link to a heading with code in it failed, because the
    code was removed before the heading was turned into an anchor."""

    def setUp(self):
        check_links._anchor_cache.clear()
        self.tmp = tempfile.TemporaryDirectory()
        self.root = self.tmp.name

    def tearDown(self):
        self.tmp.cleanup()

    def test_link_to_heading_with_code_resolves(self):
        # The failing input, pinned: it was reported as a missing anchor before the fix.
        write(self.root, "a.md", "# The `checks` job\n\n[x](#the-checks-job) [y](b.md#run-make-test-first)\n")
        write(self.root, "b.md", "## Run `make test` first\n")
        _, errors, _ = check_links.run(self.root)
        self.assertEqual(errors, [])

    def test_link_written_as_code_is_still_ignored(self):
        write(self.root, "a.md", "# Title\n\nUse `[x](#gone)` and `<a id=\"fake\">`.\n\n[real](#fake)\n")
        _, errors, _ = check_links.run(self.root)
        self.assertEqual(len(errors), 1)
        self.assertIn("missing anchor #fake", errors[0])

    def test_anchors_match_what_github_rendered(self):
        with open(os.path.join(FIXTURES, "github-heading-anchors.txt"), encoding="utf-8") as fh:
            want = [line.strip() for line in fh if line.strip() and not line.startswith("#")]
        path = os.path.join(FIXTURES, "github-headings.md")
        got = check_links.unique_slugs(check_links.heading_titles(path))
        self.assertEqual(got, want)

    def test_property_code_span_keeps_slug(self):
        """Wrapping any plain word of a heading in backticks never changes its anchor."""
        rng = random.Random(20261224)
        alphabet = "abcdefghijklmnopqrstuvwxyz0123456789.-/:()"
        for _ in range(500):
            words = ["".join(rng.choice(alphabet) for _ in range(rng.randint(1, 8))) for _ in range(rng.randint(1, 6))]
            plain = " ".join(words)
            i = rng.randrange(len(words))
            coded = " ".join(f"`{w}`" if j == i else w for j, w in enumerate(words))
            self.assertEqual(check_links.slugify(coded), check_links.slugify(plain), coded)

    def test_property_every_heading_is_reachable(self):
        """For random headings, repeats included, a link to each anchor resolves and anchors stay distinct."""
        rng = random.Random(1202)
        pieces = ["Dup", "Dup-1", "`code`", "snake_case", "_em_", "a & b", "C#", "Café", "x  y", "[link](https://e.x)", "v2.0"]
        for case in range(60):
            titles = [" ".join(rng.choice(pieces) for _ in range(rng.randint(1, 3))) for _ in range(rng.randint(1, 8))]
            slugs = check_links.unique_slugs(titles)
            self.assertEqual(len(set(slugs)), len(slugs), titles)
            for slug in slugs:
                self.assertRegex(slug, r"^[\w\-]*$")
            body = "\n\n".join(f"## {t}" for t in titles)
            links = " ".join(f"[{n}](#{s})" for n, s in enumerate(slugs) if s)
            check_links._anchor_cache.clear()
            write(self.root, f"c{case}.md", f"{body}\n\n{links}\n")
        _, errors, _ = check_links.run(self.root)
        self.assertEqual(errors, [])

    def test_front_matter_is_not_a_heading(self):
        text = "---\nname: x\ndescription: y\n---\n\n# Real\n\nText\n---\n"
        self.assertEqual(check_links.heading_titles_from_text(text), ["Real", "Text"])

    def test_closing_hashes_need_a_space(self):
        self.assertEqual(check_links.heading_titles_from_text("## C#\n## Done ##\n"), ["C#", "Done"])


class RepoTests(unittest.TestCase):
    def test_this_repo_has_no_broken_links(self):
        check_links._anchor_cache.clear()
        _, errors, _ = check_links.run(ROOT)
        self.assertEqual(errors, [], "\n".join(errors))


if __name__ == "__main__":
    unittest.main()
