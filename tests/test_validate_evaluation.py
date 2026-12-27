import copy
import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/validate_evaluation.py"

def fixture():
    m = json.loads((ROOT / "templates/evaluation-manifest.json").read_text())
    r = {"schema_version": 1, "evaluation_id": m["evaluation_id"],
         "manifest_sha256": "", "grader": m["grader"].copy(),
         "cases": [{"id": c["id"], "input_sha256": c["input_sha256"], "status": "graded", "actual": c["expected"]} for c in m["cases"]],
         "property_replays": [{"id": p["id"], "minimized_input_sha256": p["minimized_input_sha256"], "status": "passed"} for p in m["property_replays"]],
         "mutants": [{"id": x, "outcome": "killed_by_assertion"} for x in m["mutants"]]}
    return m, r

def run(m, r, *, freeze=None, raw_result=None, receipt_sha=None):
    with tempfile.TemporaryDirectory() as td:
        p, q = Path(td, "manifest.json"), Path(td, "results.json")
        p.write_text(json.dumps(m))
        sha = hashlib.sha256(p.read_bytes()).hexdigest()
        r = copy.deepcopy(r)
        r["manifest_sha256"] = receipt_sha if receipt_sha is not None else sha
        q.write_text(json.dumps(r) if raw_result is None else raw_result)
        proc = subprocess.run([sys.executable, "-I", str(SCRIPT), str(p), str(q),
                               "--expected-manifest-sha256", freeze or sha], capture_output=True, text=True)
        return proc.returncode, json.loads(proc.stdout)

class EvaluationCLI(unittest.TestCase):
    def assertHold(self, m, r, **kw):
        code, out = run(m,r,**kw)
        self.assertEqual(code, 2)
        self.assertEqual(out["status"],"HOLD")
        return out
    def test_valid(self):
        code,out = run(*fixture())
        self.assertEqual(code,0); self.assertEqual(out["status"],"COMPLETE")
        self.assertEqual(out["splits"]["train"]["expected"],1)
        self.assertEqual(out["splits"]["holdout"]["correct"],1)
        self.assertFalse(out["release_authorized"])
    def test_absent_duplicate_extra(self):
        for target in ("cases","property_replays","mutants"):
            for variant in ("missing","duplicate","extra"):
                with self.subTest(target=target, variant=variant):
                    m,r=fixture()
                    if variant=="missing": r[target].pop()
                    elif variant=="duplicate": r[target].append(r[target][0].copy())
                    else: r[target].append(dict(r[target][0],id="unexpected"))
                    self.assertHold(m,r)
    def test_wrong_frozen_manifest_and_label_identity(self):
        m,r=fixture();self.assertHold(m,r,freeze="0"*64)
        m,r=fixture();m["cases"][0]["label_author"]=m["grader"]["author"];self.assertHold(m,r)
    def test_incomplete_vs_correct_held_label(self):
        for status in ("held","error","skipped"):
            m,r=fixture();r["cases"][1].update(status=status,actual=None)
            out=self.assertHold(m,r)
            self.assertEqual(out["splits"]["holdout"][status],1)
            self.assertEqual(out["splits"]["holdout"]["expected"],1)
        m,r=fixture();r["cases"][1]["actual"]="accept"
        self.assertEqual(self.assertHold(m,r)["splits"]["holdout"]["incorrect"],1)
    def test_mutant_classes(self):
        for outcome in ("survived","crash","timeout","invalid","not_run"):
            m,r=fixture();r["mutants"][0]["outcome"]=outcome
            self.assertEqual(self.assertHold(m,r)["mutations"][outcome],1)
    def test_replay_digest_and_status(self):
        for change in ({"minimized_input_sha256":"0"*64},{"status":"failed"},{"status":"error"},{"status":"not_run"}):
            m,r=fixture();r["property_replays"][0].update(change);self.assertHold(m,r)
    def test_wrong_grader_and_input_digest(self):
        m,r=fixture();r["grader"]["version"]="different";self.assertHold(m,r)
        m,r=fixture();r["cases"][0]["input_sha256"]="0"*64;self.assertHold(m,r)
    def test_duplicate_json_key(self):
        self.assertHold(*fixture(),raw_result='{"schema_version":1,"schema_version":1}')
    def test_empty_or_relabelled_manifest(self):
        for change in ("empty","duplicate","all_train","unknown_replay_case"):
            m,r=fixture()
            if change=="empty":m["cases"]=[]
            elif change=="duplicate":m["cases"].append(m["cases"][0].copy())
            elif change=="all_train":m["cases"][1]["split"]="train"
            else:m["property_replays"][0]["case_id"]="not-present"
            self.assertHold(m,r)
    def test_receipt_binding_and_cross_split_leakage(self):
        m,r=fixture();self.assertHold(m,r,receipt_sha="0"*64)
        m,r=fixture();m["cases"][1]["input_sha256"]=m["cases"][0]["input_sha256"]
        r["cases"][1]["input_sha256"]=m["cases"][0]["input_sha256"]
        self.assertHold(m,r)
    def test_duplicate_input_digest_never_inflates_denominator(self):
        import itertools
        for source_index, target_split, expected in itertools.product(
                range(2), ("train", "holdout"), ("same", "conflicting")):
            with self.subTest(source_index=source_index, target_split=target_split, expected=expected):
                m,r=fixture()
                duplicate=dict(m["cases"][source_index],id="duplicate-input-new-id",split=target_split)
                if expected=="conflicting":duplicate["expected"]="contradictory-label"
                m["cases"].append(duplicate)
                r["cases"].append({"id":duplicate["id"],"input_sha256":duplicate["input_sha256"],
                                   "status":"graded","actual":duplicate["expected"]})
                self.assertHold(m,r)

    def test_generated_case_partitions(self):
        import itertools
        for order in itertools.permutations(range(2)):
            for a,b in itertools.product(("correct","incorrect","held","error","skipped"),repeat=2):
                m,r=fixture()
                for row,outcome,case in zip(r["cases"],(a,b),m["cases"]):
                    if outcome=="incorrect":row["actual"]="different"
                    elif outcome!="correct":row.update(status=outcome,actual=None)
                r["cases"]=[r["cases"][i] for i in order]
                code,out=run(m,r)
                self.assertEqual(code,0 if a==b=="correct" else 2)
                for split,outcome in (("train",a),("holdout",b)):
                    counts=out["splits"][split]
                    self.assertEqual(counts["expected"],1)
                    self.assertEqual(counts[outcome],1)
                    self.assertEqual(sum(v for k,v in counts.items() if k!="expected"),1)
    def test_missing_denominator_and_extra_disclosed(self):
        m,r=fixture();r["cases"].pop()
        r["cases"].append(dict(r["cases"][0],id="not-frozen"))
        out=self.assertHold(m,r)
        self.assertEqual(out["splits"]["holdout"]["missing"],1)
        self.assertEqual(out["splits"]["holdout"]["expected"],1)
        self.assertEqual(out["id_discrepancies"],[{"collection":"cases","missing_ids":["holdout-001"],"extra_ids":["not-frozen"]}])
    def test_empty_replays_mutants_not_claimed(self):
        m,r=fixture()
        for k in ("property_replays","mutants"):m[k]=[];r[k]=[]
        code,out=run(m,r);self.assertEqual(code,0)
        self.assertEqual(out["mutations"]["expected"],0)
        self.assertEqual(out["replays"]["expected"],0)

if __name__ == "__main__": unittest.main()
