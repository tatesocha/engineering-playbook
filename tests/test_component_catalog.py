import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from check_component_catalog import Invalid, validate  # noqa: E402

CATALOG = ROOT / "templates/component-catalog.json"
SCRIPT = ROOT / "scripts/check_component_catalog.py"
REV = "1" * 40
OTHER = "2" * 40
STAMP = "2026-12-27T12:00:00Z"


def fixture():
    return json.loads(CATALOG.read_text(encoding="utf-8"))


def approved():
    catalog = fixture()
    comp = catalog["components"][0]
    comp["build"].update(status="observed", source_revision=REV, artifact_ref="artifact:one",
                         evidence_ref="receipts/build", observed_at=STAMP, hold=None)
    comp["runtimes"][0].update(status="observed", source_revision=REV, artifact_ref="artifact:one",
                               runtime_ref="preview:one", evidence_ref="receipts/runtime", observed_at=STAMP, hold=None)
    catalog["decisions"][0]["status"] = "accepted"
    req = catalog["requirements"][0]
    req.update(status="verified", hold=None)
    req["tests"][0].update(result="pass", evidence_ref="receipts/local", source_revision=REV, observed_at=STAMP)
    req["tests"].append(dict(test_ref="tests/example_worker_test.py::test_runtime", scope="runtime", result="pass",
                             evidence_ref="receipts/runtime-test", source_revision=REV, artifact_ref="artifact:one",
                             environment="preview", runtime_ref="preview:one", observed_at=STAMP))
    return catalog


def run_file(path, *args):
    return subprocess.run([sys.executable, "-I", str(SCRIPT), str(path), *args], capture_output=True, text=True)


class CatalogTests(unittest.TestCase):
    def test_cli_template_is_valid_but_not_ready(self):
        result = run_file(CATALOG)
        self.assertEqual(result.returncode, 0)
        self.assertIn("4 holds; no evidence verified", result.stdout)
        self.assertEqual(run_file(CATALOG, "--require-ready").returncode, 1)

    def test_verified_example(self):
        catalog = approved()
        self.assertEqual(validate(catalog), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text(json.dumps(catalog))
            scope = Path(tmp) / "scope.json"
            scope.write_text(json.dumps({"components": {"example-worker": {"environments": ["preview"],
                           "requirements": {"REQ-EXAMPLE-001": ["local", "runtime"]}}}}))
            result = run_file(path, "--require-ready", "--expected-scope", str(scope), "--max-age-hours", "12",
                              "--as-of", "2026-12-27T23:00:00Z")
            self.assertEqual(result.returncode, 0, result.stdout)
            self.assertIn("not independently attested release readiness", result.stdout)

    def test_duplicate_json_keys_refused_at_entry_point(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "catalog.json"
            raw = CATALOG.read_text()
            p.write_text(raw.replace('"schema_version": 1', '"schema_version": 1, "schema_version": 1'))
            result = run_file(p)
            self.assertEqual(result.returncode, 1)
            self.assertIn("duplicate key", result.stdout)

    def test_references_and_duplicate_rows(self):
        for kind in ("components", "decisions", "requirements"):
            c = fixture()
            c[kind].append(copy.deepcopy(c[kind][0]))
            with self.subTest(kind=kind), self.assertRaises(Invalid):
                validate(c)
        for deps in [["missing"], ["example-worker"], ["x", "x"]]:
            c = fixture()
            c["components"][0]["dependencies"] = deps
            with self.subTest(deps=deps), self.assertRaises(Invalid):
                validate(c)
        c = fixture()
        c["components"][0]["runtimes"] *= 2
        with self.assertRaises(Invalid):
            validate(c)

    def test_current_version_drift_kept_as_hold_not_claimed_ready(self):
        c = approved()
        c["components"][0]["source"]["revision"] = OTHER
        with self.assertRaises(Invalid):
            validate(c)
        c["requirements"][0].update(status="hold", hold="source changed; repeat proof")
        holds = validate(c)
        self.assertIn("example-worker/build-drift", holds)
        self.assertIn("example-worker/preview/drift", holds)
        self.assertIn("REQ-EXAMPLE-001", holds)
        self.assertEqual(c["components"][0]["runtimes"][0]["source_revision"], REV)

    def test_verified_requires_every_scope_and_reference(self):
        mutations = [
            ("missing scope", lambda c: c["requirements"][0]["tests"].pop()),
            ("failed", lambda c: c["requirements"][0]["tests"][0].update(result="fail")),
            ("skipped", lambda c: c["requirements"][0]["tests"][0].update(result="skip")),
            ("wrong artifact", lambda c: c["requirements"][0]["tests"][1].update(artifact_ref="wrong")),
            ("wrong runtime", lambda c: c["requirements"][0]["tests"][1].update(runtime_ref="wrong")),
            ("undeclared env", lambda c: c["requirements"][0]["tests"][1].update(environment="prod")),
            ("wrong source", lambda c: c["requirements"][0]["tests"][0].update(source_revision=OTHER)),
            ("missing receipt", lambda c: c["requirements"][0]["tests"][0].update(evidence_ref=None)),
            ("proposed decision", lambda c: c["decisions"][0].update(status="proposed")),
            ("wrong decision", lambda c: c["requirements"][0].update(decision_ids=["missing"])),
            ("wrong timestamp", lambda c: c["requirements"][0]["tests"][0].update(observed_at="2026-12-27")),
            ("duplicated test", lambda c: c["requirements"][0]["tests"].append(copy.deepcopy(c["requirements"][0]["tests"][0]))),
            ("local claiming runtime", lambda c: c["requirements"][0]["tests"][0].update(runtime_ref="preview:one")),
        ]
        for name, mutate in mutations:
            c = approved()
            mutate(c)
            with self.subTest(name=name), self.assertRaises(Invalid):
                validate(c)

    def test_supersession_chain_and_ambiguous_branch(self):
        c = approved()
        first = c["decisions"][0]
        first["status"] = "superseded"
        c["decisions"].append(dict(id="ADR-EXAMPLE-002", component="example-worker", record_ref="decisions/2.md",
                                   status="accepted", supersedes=[first["id"]]))
        c["requirements"][0]["decision_ids"] = ["ADR-EXAMPLE-002"]
        self.assertEqual(validate(c), [])
        c["decisions"].append(dict(id="ADR-EXAMPLE-003", component="example-worker", record_ref="decisions/3.md",
                                   status="accepted", supersedes=[first["id"]]))
        with self.assertRaises(Invalid):
            validate(c)
        c = fixture()
        a = c["decisions"][0]
        a.update(status="superseded", supersedes=["ADR-EXAMPLE-002"])
        c["decisions"].append(dict(id="ADR-EXAMPLE-002", component="example-worker", record_ref="decisions/2.md",
                                   status="superseded", supersedes=[a["id"]]))
        with self.assertRaisesRegex(Invalid, "cycle"):
            validate(c)

    def test_generated_identity_variations_hold(self):
        # Across each independently varied scope/source/build/runtime reference, a VERIFIED row remains invalid.
        for i in range(1, 11):
            replacements = {"source_revision": f"{i + 100:040x}", "artifact_ref": f"artifact:{i+1}",
                            "runtime_ref": f"preview:{i+1}", "environment": f"preview-{i}"}
            for field, replacement in replacements.items():
                c = approved()
                c["requirements"][0]["tests"][1][field] = replacement
                with self.subTest(i=i, field=field), self.assertRaises(Invalid):
                    validate(c)

    def test_unobserved_cannot_claim_version(self):
        c = fixture()
        c["components"][0]["build"]["source_revision"] = REV
        with self.assertRaises(Invalid):
            validate(c)
        c = fixture()
        c["components"][0]["runtimes"][0]["runtime_ref"] = "preview:one"
        with self.assertRaises(Invalid):
            validate(c)

    def test_empty_scope_is_never_ready(self):
        c = approved()
        c["requirements"] = []
        c["components"][0]["runtimes"] = []
        self.assertEqual(validate(c), ["example-worker/runtime-not-declared", "example-worker/acceptance-not-declared"])

    def test_future_receipts_refused(self):
        for target in ("build", "runtime", "test"):
            c = approved()
            row = (c["components"][0]["build"] if target == "build" else
                   c["components"][0]["runtimes"][0] if target == "runtime" else c["requirements"][0]["tests"][0])
            row["observed_at"] = "2999-01-01T00:00:00Z"
            with self.subTest(target=target), tempfile.TemporaryDirectory() as tmp:
                path = Path(tmp) / "catalog.json"
                path.write_text(json.dumps(c))
                self.assertEqual(run_file(path).returncode, 1)

    def test_ready_requires_independent_scope_and_age(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            path.write_text(json.dumps(approved()))
            self.assertNotEqual(run_file(path, "--require-ready").returncode, 0)

    def test_ready_rejects_same_version_stale_and_scope_omission(self):
        expected = {"components": {"example-worker": {"environments": ["preview"],
                     "requirements": {"REQ-EXAMPLE-001": ["local", "runtime"]}}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            scope = Path(tmp) / "scope.json"
            scope.write_text(json.dumps(expected))
            args = ("--require-ready", "--expected-scope", str(scope), "--max-age-hours", "12",
                    "--as-of", "2026-12-27T23:00:00Z")
            path.write_text(json.dumps(approved()))
            self.assertEqual(run_file(path, *args).returncode, 0)
            for target in ("build", "runtime", "test"):
                c = approved()
                row = (c["components"][0]["build"] if target == "build" else
                       c["components"][0]["runtimes"][0] if target == "runtime" else c["requirements"][0]["tests"][0])
                row["observed_at"] = "2026-12-26T12:00:00Z"
                path.write_text(json.dumps(c))
                with self.subTest(target=target):
                    self.assertNotEqual(run_file(path, *args).returncode, 0)
            c = approved()
            c["requirements"][0]["required_scopes"] = ["local"]
            c["requirements"][0]["tests"].pop()
            path.write_text(json.dumps(c))
            self.assertNotEqual(run_file(path, *args).returncode, 0)

    def test_expected_inventory_and_freshness_boundary(self):
        base = {"components": {"example-worker": {"environments": ["preview"],
                "requirements": {"REQ-EXAMPLE-001": ["local", "runtime"]}}}}
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "catalog.json"
            scope = Path(tmp) / "scope.json"
            path.write_text(json.dumps(approved()))
            scope.write_text(json.dumps(base))
            args = ("--require-ready", "--expected-scope", str(scope),
                    "--max-age-hours", "11", "--as-of", "2026-12-27T23:00:00Z")
            self.assertEqual(run_file(path, *args).returncode, 0)  # exact age boundary
            for bad in [
                None,
                {"components": {}},
                {"components": {"example-worker": {"environments": [], "requirements": base["components"]["example-worker"]["requirements"]}}},
                {"components": {"example-worker": {"environments": ["preview"], "requirements": {}}}},
            ]:
                scope.write_text(json.dumps(bad))
                self.assertNotEqual(run_file(path, *args).returncode, 0)
            scope.write_text(json.dumps(base))
            for age in ["0", "-1", "nan", "inf", "8761"]:
                self.assertNotEqual(run_file(path, "--require-ready", "--expected-scope", str(scope),
                                            "--max-age-hours", age).returncode, 0)
            self.assertNotEqual(run_file(path, "--as-of", "2999-01-01T00:00:00Z").returncode, 0)

    def test_test_scope_cannot_use_unknown_label(self):
        c = approved()
        c["requirements"][0]["required_scopes"].append("future")
        with self.assertRaises(Invalid):
            validate(c)


if __name__ == "__main__":
    unittest.main()
