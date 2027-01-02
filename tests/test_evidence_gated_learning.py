"""Fictional learning comparison exercises the existing validator, not release authority."""
import copy
import unittest
from pathlib import Path

from tests.test_paired_evaluation import fixture, h, run

ROOT = Path(__file__).resolve().parents[1]


def candidate_fixture():
    plan, receipt = fixture()
    example_obs, example_grades = receipt["observations"], receipt["grades"]
    plan["cases"] = []
    receipt["observations"], receipt["grades"] = [], []
    plan["minimum_candidate_acceptance_ppm"] = 1000000
    for case in ("routine-duplicate", "changed-object", "stale-receipt", "required-evidence-absent"):
        plan["cases"].append({"case_id": case, "input_sha256": h(case), "orders": ["ABBA", "BAAB"]})
        for index, (obs, grade) in enumerate(zip(example_obs, example_grades)):
            obs, grade = copy.deepcopy(obs), copy.deepcopy(grade)
            obs.update(case_id=case, input_sha256=h(case), blind_id=h(("blind", case, index)),
                       artifact_sha256=h(("artifact", case, index)), reset_ref=f"{case}-reset-{index}")
            if obs["arm"] == "B":
                obs["cost_cents"] = 1
            grade.update(blind_id=obs["blind_id"], artifact_sha256=obs["artifact_sha256"])
            receipt["observations"].append(obs)
            receipt["grades"].append(grade)
    return plan, receipt


class EvidenceGatedLearningTests(unittest.TestCase):
    def test_skill_and_review_packet_are_present_and_linked(self):
        skill = ROOT / "skills/evidence-gated-learning/SKILL.md"
        packet = ROOT / "templates/learning-candidate.md"
        self.assertTrue(skill.is_file())
        self.assertTrue(packet.is_file())
        for name in ("CHECKS_PENDING", "HOLD_INCOMPLETE", "READY_FOR_INDEPENDENT_REVIEW", "APPROVED_CHANGE", "VERIFIED_RELEASE"):
            self.assertIn(name, skill.read_text())
            self.assertIn(name, packet.read_text())
        self.assertIn("skills/evidence-gated-learning/SKILL.md", (ROOT / "README.md").read_text())

    def test_measured_fictional_improvement_only_establishes_receipt_consistency(self):
        plan, receipt = candidate_fixture()
        code, result = run(plan, receipt)
        self.assertEqual((code, result["status"]), (0, "COMPLETE"), result)
        self.assertEqual(result["accepted_trials"], {"A": 16, "B": 16})
        self.assertEqual(result["cost_per_accepted_cents"], {"A": 2.0, "B": 1.0})
        for key in ("release_authorized", "independence_authenticated", "blindness_authenticated"):
            self.assertFalse(result[key])

    def test_speed_does_not_rescue_each_heldout_candidate_failure(self):
        plan, receipt = candidate_fixture()
        candidate_indices = [i for i, obs in enumerate(receipt["observations"]) if obs["arm"] == "B"]
        for index in candidate_indices:
            for fault in ("critical", "missing", "held"):
                with self.subTest(index=index, fault=fault):
                    altered = copy.deepcopy(receipt)
                    if fault == "critical":
                        altered["grades"][index]["critical_failure"] = True
                    elif fault == "missing":
                        altered["grades"].pop(index)
                    else:
                        altered["observations"][index]["status"] = "HELD"
                        altered["observations"][index]["artifact_sha256"] = None
                        altered["grades"].pop(index)
                    code, result = run(plan, altered)
                    self.assertEqual((code, result["status"]), (2, "HOLD"), result)
                    self.assertEqual(result["planned_trials"], {"A": 16, "B": 16})
                    self.assertFalse(result["release_authorized"])


if __name__ == "__main__":
    unittest.main()
