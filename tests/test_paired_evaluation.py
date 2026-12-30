"""Actual CLI regression for paired instruction comparison receipts."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "validate_evaluation.py"

def h(value):
    return hashlib.sha256(str(value).encode()).hexdigest()

def fixture():
    plan = {
        "schema_version": 1, "comparison_id": "fictional-pair",
        "author": "builder", "arms": {"A": h("baseline"), "B": h("candidate")},
        "mechanics_sha256": h("same-code-types-tests"), "environment_sha256": h("reset"),
        "model_sha256": h("same-model"), "rubric_sha256": h("same-rubric"),
        "minimum_candidate_acceptance_ppm": 750000, "max_acceptance_degradation_ppm": 0,
        "cases": [{"case_id": "heldout-task", "input_sha256": h("task"), "orders": ["ABBA", "BAAB"]}]
    }
    receipt = {
        "schema_version": 1, "comparison_id": plan["comparison_id"], "manifest_sha256": "",
        "runner": "collector", "parity_review": {"reviewer": "independent-reader", "evidence_ref": "fictional-diff", "status": "PASS"},
        "blind_review": {"reviewer": "independent-grader", "rubric_sha256": plan["rubric_sha256"], "evidence_ref": "fictional-blind-artifacts", "leakage_audit": "PASS"},
        "observations": [], "grades": []
    }
    for b, pattern in enumerate(plan["cases"][0]["orders"], 1):
        for s, arm in enumerate(pattern, 1):
            code=h(f"opaque-{b}-{s}")
            receipt["observations"].append({
                "case_id":"heldout-task","block":b,"slot":s,"arm":arm,"arm_sha256":plan["arms"][arm],
                "input_sha256":h("task"),"mechanics_sha256":plan["mechanics_sha256"],
                "environment_sha256":plan["environment_sha256"],"model_sha256":plan["model_sha256"],
                "reset_ref":f"reset-{b}-{s}","artifact_sha256":h(f"artifact-{b}-{s}"),
                "blind_id":code, "elapsed_ms":100 if arm=="A" else 80,"cost_cents":2,
                "status":"OBSERVED"})
            receipt["grades"].append({"blind_id":code,"acceptance":"PASS","critical_failure":False,
                                      "artifact_sha256":h(f"artifact-{b}-{s}")})
    return plan, receipt

def run(plan, receipt):
    with tempfile.TemporaryDirectory() as tmp:
        m,r=Path(tmp)/"manifest.json",Path(tmp)/"receipt.json"
        raw=json.dumps(plan).encode();m.write_bytes(raw)
        receipt=copy.deepcopy(receipt);receipt["manifest_sha256"]=hashlib.sha256(raw).hexdigest()
        r.write_text(json.dumps(receipt))
        got=subprocess.run([sys.executable,"-I",str(SCRIPT),str(m),str(r),
                            "--expected-manifest-sha256",hashlib.sha256(raw).hexdigest(),"--paired-comparison"],
                            capture_output=True,text=True)
        try:return got.returncode,json.loads(got.stdout)
        except ValueError:return got.returncode,{"status":"CLI_UNAVAILABLE","stderr":got.stderr}

class PairedComparisonTests(unittest.TestCase):
    def test_balanced_exact_receipt_accepts_structural_completeness_only(self):
        m,r=fixture();rc,out=run(m,r)
        self.assertEqual((rc,out["status"]),(0,"COMPLETE"),out)
        self.assertEqual(out["planned_trials"],{"A":4,"B":4})
        self.assertEqual(out["accepted_trials"],{"A":4,"B":4})
        self.assertEqual(out["median_within_block_delta_ms"],-20)
        self.assertEqual(out["cost_per_accepted_cents"],{"A":2.0,"B":2.0})
        self.assertFalse(out["release_authorized"])
        self.assertFalse(out["blindness_authenticated"])
        self.assertFalse(out["independence_authenticated"])

    def test_missing_failed_and_critical_trials_never_disappear_from_denominator(self):
        for change in ("missing_observation","missing_grade","critical","lower_quality","held","zero_data","zero_accepted_baseline"):
            m,r=fixture()
            if change=="missing_observation":r["observations"].pop();r["grades"].pop()
            elif change=="missing_grade":r["grades"].pop()
            elif change=="critical":r["grades"][1]["critical_failure"]=True
            elif change=="lower_quality":r["grades"][1]["acceptance"]="FAIL"
            elif change=="held":r["observations"][1]["status"]="HELD";r["observations"][1]["artifact_sha256"]=None;r["grades"].pop(1)
            elif change=="zero_data":r["observations"]=[];r["grades"]=[]
            else:
                for obs,grade in zip(r["observations"],r["grades"]):
                    if obs["arm"]=="A":grade["acceptance"]="FAIL"
            with self.subTest(change=change):
                rc,out=run(m,r)
                self.assertEqual((rc,out["status"]),(2,"HOLD"),out)
                self.assertEqual(out["planned_trials"],{"A":4,"B":4})
                self.assertFalse(out["release_authorized"])

    def test_order_parity_and_leakage_are_not_valid_comparisons(self):
        for change in ("empty_cases","unbalanced","order","arm","mechanics","env","model","reset","leakage","arm_in_grade",
                       "same_arms","missing_quality_floor","wrong_digest","mixed_artifact","reviewer_missing","parity_missing","same_reviewer","orphan_grade","duplicate_grade"):
            m,r=fixture()
            if change=="empty_cases":m["cases"]=[]
            elif change=="unbalanced":m["cases"][0]["orders"]=["ABBA","ABBA"]
            elif change=="order":r["observations"][0],r["observations"][1]=r["observations"][1],r["observations"][0]
            elif change=="arm":r["observations"][1]["arm"]="A"
            elif change=="mechanics":r["observations"][1]["mechanics_sha256"]=h("new code")
            elif change=="env":r["observations"][1]["environment_sha256"]=h("new env")
            elif change=="model":r["observations"][1]["model_sha256"]=h("new model")
            elif change=="reset":r["observations"][1]["reset_ref"]=r["observations"][0]["reset_ref"]
            elif change=="leakage":r["blind_review"]["leakage_audit"]="FAIL"
            elif change=="arm_in_grade":r["grades"][0]["arm"]="B"
            elif change=="same_arms":m["arms"]["B"]=m["arms"]["A"]
            elif change=="missing_quality_floor":m.pop("minimum_candidate_acceptance_ppm")
            elif change=="wrong_digest":r["observations"][1]["arm_sha256"]=h("wrong treatment")
            elif change=="mixed_artifact":r["grades"][1]["artifact_sha256"]=h("different")
            elif change=="reviewer_missing":r["blind_review"]=None
            elif change=="parity_missing":r["parity_review"]=None
            elif change=="same_reviewer":r["blind_review"]["reviewer"]=r["runner"]
            elif change=="orphan_grade":r["observations"].pop()
            elif change=="duplicate_grade":r["grades"].append(r["grades"][0].copy())
            with self.subTest(change=change):
                rc,out=run(m,r);self.assertEqual((rc,out["status"]),(2,"HOLD"),out)

    def test_generated_each_missing_trial_and_adjacent_order_swap(self):
        for index in range(8):
            m,r=fixture();r["observations"].pop(index);r["grades"].pop(index)
            rc,out=run(m,r)
            self.assertEqual((rc,out["status"]),(2,"HOLD"),(index,out))
            self.assertEqual(out["planned_trials"],{"A":4,"B":4})
            self.assertEqual(out["observed_trials"],7)
        for index in range(7):
            m,r=fixture();r["observations"][index:index+2]=reversed(r["observations"][index:index+2])
            rc,out=run(m,r)
            self.assertEqual((rc,out["status"]),(2,"HOLD"),(index,out))

    def test_known_digest_or_role_is_not_an_opaque_blind_identifier(self):
        # Exposure is only the directly observable alias, not a claim that all other IDs prove blindness.
        aliases = ("arm_a","arm_b","mechanics","environment","model","rubric","case_input","artifact_self",
                   "artifact_later","comparison","author","runner","parity","blind_reviewer","reset","parity_ref","blind_ref")
        for alias in aliases:
            m,r=fixture()
            if alias.startswith("arm_"): leaked=m["arms"][alias[-1].upper()]
            elif alias in ("mechanics","environment","model","rubric"): leaked=m[alias+"_sha256"]
            elif alias=="case_input": leaked=m["cases"][0]["input_sha256"]
            elif alias=="artifact_self": leaked=r["observations"][0]["artifact_sha256"]
            elif alias=="artifact_later": leaked=r["observations"][-1]["artifact_sha256"]
            else:
                leaked=h("named-identity-"+alias)
                if alias=="comparison":m["comparison_id"]=r["comparison_id"]=leaked
                elif alias=="author":m["author"]=leaked
                elif alias=="runner":r["runner"]=leaked
                elif alias=="parity":r["parity_review"]["reviewer"]=leaked
                elif alias=="blind_reviewer":r["blind_review"]["reviewer"]=leaked
                elif alias=="reset":r["observations"][-1]["reset_ref"]=leaked
                elif alias=="parity_ref":r["parity_review"]["evidence_ref"]=leaked
                elif alias=="blind_ref":r["blind_review"]["evidence_ref"]=leaked
            r["observations"][0]["blind_id"]=r["grades"][0]["blind_id"]=leaked
            with self.subTest(alias=alias):
                rc,out=run(m,r)
                self.assertEqual((rc,out["status"]),(2,"HOLD"),out)
                self.assertEqual(out["planned_trials"],{"A":4,"B":4})
                self.assertIsNone(out["median_within_block_delta_ms"])
                self.assertFalse(out["blindness_authenticated"])

    def test_parity_reviewer_with_arm_access_cannot_also_grade_blind(self):
        for casefold in (False,True):
            m,r=fixture();who=r["parity_review"]["reviewer"]
            r["blind_review"]["reviewer"]=who.upper() if casefold else who
            with self.subTest(casefold=casefold):
                rc,out=run(m,r)
                self.assertEqual((rc,out["status"]),(2,"HOLD"),out)
                self.assertEqual(out["planned_trials"],{"A":4,"B":4})
                self.assertIsNone(out["median_within_block_delta_ms"])
                self.assertFalse(out["independence_authenticated"])

    def test_identical_artifact_grade_conflict_preserves_denominator(self):
        # Nominal A and B would each pass 3/4; inconsistent grade on exact same
        # task+artifact+frozen rubric must HOLD regardless of the quality threshold.
        for indexes in ((0,1,2),(3,4,5),(1,3,6)):
            m,r=fixture()
            # Use one actual A and one actual B as failures, the third pass.
            fail_a=next(i for i in indexes if r["observations"][i]["arm"]=="A")
            fail_b=next(i for i in indexes if r["observations"][i]["arm"]=="B")
            same=r["observations"][indexes[0]]["artifact_sha256"]
            for i in indexes:r["observations"][i]["artifact_sha256"]=r["grades"][i]["artifact_sha256"]=same
            for i in (fail_a,fail_b):r["grades"][i]["acceptance"]="FAIL"
            with self.subTest(indexes=indexes):
                rc,out=run(m,r);self.assertEqual((rc,out["status"]),(2,"HOLD"),out)
                self.assertIn("same case and artifact have inconsistent grades",out["reasons"])
                self.assertEqual(out["planned_trials"],{"A":4,"B":4})
                self.assertEqual(out["graded_trials"],8)
                self.assertIsNone(out["median_within_block_delta_ms"])

    def test_identical_consistent_artifact_can_be_repeated(self):
        m,r=fixture();same=r["observations"][0]["artifact_sha256"]
        for i in range(8):
            r["observations"][i]["artifact_sha256"]=r["grades"][i]["artifact_sha256"]=same
        rc,out=run(m,r)
        self.assertEqual((rc,out["status"]),(0,"COMPLETE"),out)
        self.assertEqual(out["accepted_trials"],{"A":4,"B":4})
        self.assertFalse(out["blindness_authenticated"])

    def test_same_artifact_on_distinct_tasks_may_receive_different_grades(self):
        m,r=fixture();same=r["observations"][0]["artifact_sha256"]
        m["cases"].append({"case_id":"distinct-task","input_sha256":h("another task"),"orders":["ABBA","BAAB"]})
        for i,o in enumerate(copy.deepcopy(r["observations"])):
            o["case_id"]="distinct-task";o["input_sha256"]=h("another task")
            o["blind_id"]=h("distinct-blind-"+str(i));o["reset_ref"]="distinct-reset-"+str(i)
            # Same bytes, different requested task; let two observations fail
            # across opposite arms. Other trials still accepted, floor is 6/8.
            if i in (0,1):o["artifact_sha256"]=same
            r["observations"].append(o)
            r["grades"].append({"blind_id":o["blind_id"],"artifact_sha256":o["artifact_sha256"],
                                "acceptance":"FAIL" if i in (0,1) else "PASS","critical_failure":False})
        rc,out=run(m,r)
        self.assertEqual((rc,out["status"]),(0,"COMPLETE"),out)
        self.assertEqual(out["planned_trials"],{"A":8,"B":8})
        self.assertEqual(out["accepted_trials"],{"A":7,"B":7})

if __name__=="__main__":unittest.main()
