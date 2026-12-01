import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, os.path.join(ROOT, "skills", "bug-hunt", "scripts"))
import dep_audit  # noqa: E402


def write(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


class ParserTests(unittest.TestCase):
    def test_package_lock_v3_and_v1(self):
        v3 = json.dumps({"lockfileVersion": 3, "packages": {"": {"name": "app"},
                         "node_modules/lodash": {"version": "4.17.15"},
                         "node_modules/@scope/pkg": {"version": "1.0.0"},
                         "node_modules/a/node_modules/lodash": {"version": "4.17.21"},
                         "packages/local": {"link": True}}})
        self.assertEqual(dep_audit.parse_package_lock(v3),
                         {("lodash", "4.17.15"), ("@scope/pkg", "1.0.0"), ("lodash", "4.17.21")})
        v1 = json.dumps({"lockfileVersion": 1, "dependencies": {"a": {"version": "1.0.0", "dependencies": {
            "b": {"version": "2.0.0"}}}, "c": {"version": "file:../c"}}})
        self.assertEqual(dep_audit.parse_package_lock(v1), {("a", "1.0.0"), ("b", "2.0.0")})

    def test_pnpm_lock(self):
        text = ("lockfileVersion: '9.0'\nimporters:\n  .:\n    dependencies:\n      next: 15.0.0\n"
                "packages:\n  next@15.0.0:\n    resolution: {}\n  '@supabase/ssr@0.5.1':\n    resolution: {}\n"
                "  /old-style@1.2.3:\n    resolution: {}\nsnapshots:\n  zzz@9.9.9: {}\n")
        self.assertEqual(dep_audit.parse_pnpm_lock(text),
                         {("next", "15.0.0"), ("@supabase/ssr", "0.5.1"), ("old-style", "1.2.3")})

    def test_yarn_lock_v1_and_berry(self):
        v1 = '# yarn\n\n"lodash@^4.17.0", lodash@^4.17.15:\n  version "4.17.15"\n  resolved "x"\n\n"@a/b@^1.0.0":\n  version "1.2.0"\n'
        self.assertEqual(dep_audit.parse_yarn_lock(v1), {("lodash", "4.17.15"), ("@a/b", "1.2.0")})
        berry = '"lodash@npm:^4.17.0":\n  version: 4.17.21\n  resolution: "lodash@npm:4.17.21"\n'
        self.assertEqual(dep_audit.parse_yarn_lock(berry), {("lodash", "4.17.21")})

    def test_requirements_pins_only(self):
        text = "Requests==2.19.0\nflask[async] == 2.3.3  # web\nunpinned>=1\n-e .\n# comment==1\n"
        self.assertEqual(dep_audit.parse_requirements(text), {("requests", "2.19.0"), ("flask", "2.3.3")})

    def test_pipfile_and_toml_locks(self):
        pip = json.dumps({"default": {"Django": {"version": "==4.2.0"}}, "develop": {"pytest": {"version": "==8.0.0"}}})
        self.assertEqual(dep_audit.parse_pipfile_lock(pip), {("django", "4.2.0"), ("pytest", "8.0.0")})
        toml = ('[[package]]\nname = "Modal"\nversion = "0.64.0"\n\n[[package]]\nname = "app"\nversion = "0.1.0"\n'
                'source = { editable = "." }\n')
        self.assertEqual(dep_audit.parse_toml_packages(toml), {("modal", "0.64.0")})


class RangeTests(unittest.TestCase):
    def test_in_range(self):
        self.assertTrue(dep_audit.in_range("4.17.15", "<4.17.21"))
        self.assertFalse(dep_audit.in_range("4.17.21", "<4.17.21"))
        self.assertTrue(dep_audit.in_range("1.2.0", ">=1.0.0 <1.2.6"))
        self.assertFalse(dep_audit.in_range("1.2.8", ">=1.0.0 <1.2.6"))
        self.assertTrue(dep_audit.in_range("0.4.0", ">=1.0.0 <1.2.6 || <0.5.0"))
        self.assertTrue(dep_audit.in_range("2.0.0-beta.1", "<2.0.0"))
        self.assertTrue(dep_audit.in_range("3.0.0", "*"))
        self.assertTrue(dep_audit.in_range("1.0.0", "=1.0.0"))


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = self.tmp.name
        write(self.repo, "package-lock.json", json.dumps({"lockfileVersion": 3, "packages": {
            "node_modules/lodash": {"version": "4.17.15"}, "node_modules/minimist": {"version": "1.2.8"}}}))
        write(self.repo, "api/requirements.txt", "requests==2.19.0\n")
        write(self.repo, "node_modules/x/package-lock.json", "{}")  # vendored: ignored

    def tearDown(self):
        self.tmp.cleanup()

    def test_offline_sends_nothing(self):
        def boom(*a, **k):
            raise AssertionError("network used in offline mode")
        r = dep_audit.audit(self.repo, offline=True, post=boom, get=boom)
        self.assertEqual(r["packages"], {"npm": 2, "PyPI": 1})
        self.assertEqual(r["lockfiles"], ["api/requirements.txt", "package-lock.json"])
        self.assertEqual(r["advisories"], [])

    def test_lookups_match_versions_and_dedupe_aliases(self):
        sent = {}

        def post(url, body):
            sent.update(body)
            return {"lodash": [{"url": "https://github.com/advisories/GHSA-aaaa", "severity": "high",
                                "title": "bad", "vulnerable_versions": "<4.17.21"}],
                    "minimist": [{"url": "https://github.com/advisories/GHSA-bbbb", "severity": "moderate",
                                  "title": "old", "vulnerable_versions": "<1.2.6"}]}

        def get(url):
            self.assertIn("/requests/2.19.0/json", url)
            return {"vulnerabilities": [
                {"id": "PYSEC-1", "aliases": ["GHSA-cccc"], "fixed_in": ["2.20.0"], "summary": "x"},
                {"id": "GHSA-cccc", "aliases": ["PYSEC-1"], "fixed_in": ["2.20.0"]},
                {"id": "GHSA-dddd", "withdrawn": "2024-01-01"}]}

        r = dep_audit.audit(self.repo, post=post, get=get)
        self.assertEqual(sent, {"lodash": ["4.17.15"], "minimist": ["1.2.8"]})  # names and versions only
        ids = [(a["package"], a["id"]) for a in r["advisories"]]
        self.assertEqual(ids, [("lodash", "GHSA-aaaa"), ("requests", "PYSEC-1")])
        self.assertEqual(r["advisories"][0]["lockfiles"], ["package-lock.json"])
        md = dep_audit.to_markdown(r)
        self.assertIn("| high | lodash | 4.17.15 | GHSA-aaaa |", md)

    def test_lookup_failure_is_reported_not_hidden(self):
        def post(url, body):
            raise OSError("proxy refused")
        r = dep_audit.audit(self.repo, post=post, get=lambda u: {"vulnerabilities": []})
        self.assertTrue(any(e.startswith("npm: lookup failed") for e in r["errors"]))
        self.assertIn("**Not checked:**", dep_audit.to_markdown(r))


if __name__ == "__main__":
    unittest.main()
