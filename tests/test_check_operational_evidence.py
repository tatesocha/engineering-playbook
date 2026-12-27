import copy
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/check_operational_evidence.py"

def valid_record():
    return {
        "schema_version": 1, "scope": "local_synthetic", "owner_ref": "owner-a",
        "next_gate_ref": "gate-a", "planned_at": "2026-01-01T00:00:00Z",
        "checked_at": "2026-01-01T00:05:00Z", "window_start": "2026-01-01T00:01:00Z",
        "window_end": "2026-01-01T00:04:00Z", "expected_release": "a" * 40,
        "observed_release": "a" * 40, "expected_environment": "fixture", "observed_environment": "fixture",
        "release_evidence_ref": "receipt-a",
        "expected": [{"id": "completion", "metric": "completion-ratio", "unit": "ratio", "operator": "ge", "threshold": .95,
                      "min_samples": 20, "max_age_seconds": 180, "max_delay_seconds": 60, "control_expected_result": "detected"},
                     {"id": "latency", "metric": "p95-latency", "unit": "ms", "operator": "le", "threshold": 100,
                      "min_samples": 20, "max_age_seconds": 180, "max_delay_seconds": 60, "control_expected_result": "detected"}],
        "observed": [{"id": "completion", "metric": "completion-ratio", "unit": "ratio", "release": "a"*40, "environment": "fixture", "value": .95, "numerator": 19, "samples": 20,
                      "observed_at": "2026-01-01T00:03:00Z", "recorded_at": "2026-01-01T00:03:40Z", "evidence_ref": "aggregate-a"},
                     {"id": "latency", "metric": "p95-latency", "unit": "ms", "release": "a"*40, "environment": "fixture", "value": 100, "numerator": None, "samples": 20,
                      "observed_at": "2026-01-01T00:03:00Z", "recorded_at": "2026-01-01T00:03:40Z", "evidence_ref": "aggregate-b"}],
        "controls": [{"id": "completion", "scope": "local_synthetic", "expected_result": "detected", "result": "detected", "release": "a"*40, "observed_at": "2026-01-01T00:02:00Z", "evidence_ref": "control-a"},
                     {"id": "latency", "scope": "isolated_authorized", "expected_result": "detected", "result": "detected", "release": "a"*40, "observed_at": "2026-01-01T00:02:00Z", "evidence_ref": "control-b"}]
    }

PLAN_FIELDS = {"schema_version", "scope", "owner_ref", "next_gate_ref", "planned_at",
               "window_start", "window_end", "expected_release", "expected_environment", "expected"}


def plan_only(record):
    return {key: copy.deepcopy(record[key]) for key in PLAN_FIELDS}


def independent_pin(record):
    plan = plan_only(record)
    plan["expected"].sort(key=lambda row: row["id"])
    data = json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


class OperationalEvidenceCLI(unittest.TestCase):
    def invoke(self, record=None, *, raw=None, pin=None, mode="verify"):
        with tempfile.TemporaryDirectory() as d:
            p = pathlib.Path(d) / "record.json"
            p.write_text(raw if raw is not None else json.dumps(record), encoding="utf-8")
            before = p.read_bytes()
            command = [sys.executable, "-I", str(CLI)]
            if mode == "digest":
                command += ["--plan-digest", str(p)]
            elif mode == "legacy":
                command += [str(p)]
            else:
                command += ["--expected-plan-sha256", pin if pin is not None else
                            independent_pin(valid_record()), str(p)]
            got = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(before, p.read_bytes())
            return got.returncode, got.stdout.strip(), got.stderr
    def hold(self, rec):
        code, out, err = self.invoke(rec)
        self.assertEqual(code, 2, (out, err))
        self.assertTrue(out.startswith("HOLD"), out)
        self.assertEqual(err, "")
    def test_valid_boundary_and_observation_scope(self):
        for scope in ("local_synthetic", "isolated_authorized", "release_observation"):
            rec = valid_record(); rec["scope"] = scope
            code, out, err = self.invoke(rec, pin=independent_pin(rec))
            self.assertEqual(code, 0, (out, err))
            self.assertIn("RECORD_CONSISTENT", out)
            self.assertIn(scope, out)
            self.assertNotIn("VERIFIED", out)
    def test_independent_plan_digest_and_order_policy(self):
        base = valid_record()
        pin = independent_pin(base)
        code, out, err = self.invoke(plan_only(base), mode="digest")
        self.assertEqual((code, out, err), (0, "PLAN_SHA256: " + pin, ""))
        # Reordering required rows, observed rows, control rows and JSON key ordering
        # changes no semantic plan. Explicit row-order policy is by stable ID.
        for field in ("expected", "observed", "controls"):
            base[field].reverse()
        self.assertEqual(self.invoke(base, pin=pin)[0], 0)
        self.assertEqual(self.invoke(plan_only(base), mode="digest")[1], "PLAN_SHA256: " + pin)
        self.assertEqual(self.invoke(base, mode="digest")[0], 2)  # not a plan-only file
        self.assertEqual(self.invoke(base, mode="legacy")[0], 2)  # missing independent pin
        for bad in ("", "not-a-pin", "0"*64, "F"*64):
            self.assertEqual(self.invoke(base, pin=bad)[0], 2)

    def test_jointly_omitted_rows_relaxed_threshold_or_changed_plan_hold(self):
        base=valid_record(); pin=independent_pin(base)
        for removed in (0,1):
            r=valid_record()
            for group in ("expected","observed","controls"):
                r[group].pop(removed)
            code,out,_=self.invoke(r,pin=pin)
            self.assertEqual((code,out),(2,"HOLD: EXPECTED_PLAN_SHA256_MISMATCH"))
        # These would each satisfy their retrospectively relaxed threshold.
        for hits in (1, 10, 18):
            r=valid_record();r["expected"][0]["threshold"]=hits/20
            r["observed"][0].update(numerator=hits,value=hits/20)
            self.assertEqual(self.invoke(r,pin=pin)[:2],(2,"HOLD: EXPECTED_PLAN_SHA256_MISMATCH"))
        for key,value in (("scope","isolated_authorized"),("owner_ref","different-owner"),
                          ("next_gate_ref","different-gate"),("planned_at","2025-12-31T23:59:00Z"),
                          ("window_start","2026-01-01T00:00:30Z"),("window_end","2026-01-01T00:04:30Z"),
                          ("expected_release","b"*40),("expected_environment","fixture-b")):
            r=valid_record();r[key]=value
            self.assertEqual(self.invoke(r,pin=pin)[:2],(2,"HOLD: EXPECTED_PLAN_SHA256_MISMATCH"))
        for key,value in (("min_samples",19),("max_age_seconds",181),("max_delay_seconds",61),
                          ("metric","other-metric"),("unit","seconds"),("operator","ge")):
            r=valid_record();r["expected"][1][key]=value
            self.assertEqual(self.invoke(r,pin=pin)[:2],(2,"HOLD: EXPECTED_PLAN_SHA256_MISMATCH"))

    def test_negative_controls_require_distinct_receipt_rows(self):
        # Reuse of any release/observational receipt, own or another signal,
        # or of any other control row is a structural hold, not proof of detection.
        for control_index in (0, 1):
            for ref in ("receipt-a", "aggregate-a", "aggregate-b",
                        "control-b" if control_index == 0 else "control-a"):
                r=valid_record();r["controls"][control_index]["evidence_ref"]=ref
                with self.subTest(index=control_index,ref=ref):
                    self.assertEqual(self.invoke(r)[:2],(2,"HOLD: CONTROL_RECEIPT_NOT_DISTINCT"))
        r=valid_record()
        r["controls"][0]["evidence_ref"]="batch:negative:row-1"
        r["controls"][1]["evidence_ref"]="batch:negative:row-2"
        self.assertEqual(self.invoke(r)[0],0)
        # A shared positive aggregate is allowed, but neither control can cite it.
        r["observed"][0]["evidence_ref"]="batch:aggregate"
        r["observed"][1]["evidence_ref"]="batch:aggregate"
        self.assertEqual(self.invoke(r)[0],0)
        r["controls"][0]["evidence_ref"]="batch:aggregate"
        self.assertEqual(self.invoke(r)[:2],(2,"HOLD: CONTROL_RECEIPT_NOT_DISTINCT"))

    def test_template_holds(self):
        self.hold(json.loads((ROOT / "templates/operational-evidence.json").read_text()))
    def test_missing_duplicate_unexpected_required_groups(self):
        for key in ("expected", "observed", "controls"):
            for transform in (lambda x: [], lambda x: x[:-1], lambda x: x + [x[0]], lambda x: x+[dict(x[0], id="unexpected")]):
                r=valid_record();r[key]=transform(r[key])
                with self.subTest(key=key, value=len(r[key])):self.hold(r)
    def test_threshold_and_denominator_variations(self):
        for samples in (1, 19, 20, 21, 40):
            for hits in (0, samples//2, samples):
                r=valid_record(); r["observed"][0].update(samples=samples,numerator=hits,value=hits/samples)
                code, out, err=self.invoke(r)
                with self.subTest(samples=samples,hits=hits):
                    self.assertEqual(code, 0 if samples>=20 and hits/samples>=.95 else 2, (out,err))
        for bad in (-1, 21, True, None):
            r=valid_record();r["observed"][0]["numerator"]=bad;self.hold(r)
        r=valid_record();r["observed"][0]["value"]=1;self.hold(r)
        r=valid_record();r["observed"][1]["value"]=100.01;self.hold(r)
    def test_time_identity_control_variations(self):
        changes = [
            ("planned_at","2026-01-01T00:01:01Z"),("window_end","2026-01-01T00:05:01Z"),
            ("observed_release","b"*40),("observed_environment","another"),("release_evidence_ref",None),
            ("scope","production_load")
        ]
        for k,v in changes:
            r=valid_record();r[k]=v;self.hold(r)
        for k,v in [("observed_at","2026-01-01T00:00:59Z"),("recorded_at","2026-01-01T00:04:01Z"),
                    ("recorded_at","2026-01-01T00:02:59Z"),("recorded_at","2026-01-01T00:05:01Z"),
                    ("observed_at","2026-01-01T00:04:01Z"),("evidence_ref",None),("release","b"*40),("environment","other"),("unit","ms"),("metric","wrong")]:
            r=valid_record();r["observed"][0][k]=v;self.hold(r)
        r=valid_record();r["checked_at"]="2026-01-01T00:06:01Z";self.hold(r)
        for k,v in [("scope","release_observation"),("result","not_detected"),("evidence_ref",None),("release","b"*40),("observed_at","2025-12-31T23:59:59Z"),("expected_result","not_detected")]:
            r=valid_record();r["controls"][0][k]=v;self.hold(r)
    def test_schema_and_privacy_holds(self):
        for raw in ('{"schema_version":1,"schema_version":1}', '{"x": NaN}', '[]', 'not-json'):
            code,out,err=self.invoke(raw=raw);self.assertEqual(code,2);self.assertTrue(out.startswith("HOLD"));self.assertEqual(err,"")
        for bad in (True, False, None, float('inf'), "0.95"):
            r=valid_record();r["expected"][0]["threshold"]=bad;self.hold(r)
        r=valid_record();r["observed"][0]["raw_payload"]="private-fixture-marker"
        code,out,err=self.invoke(r);self.assertEqual(code,2);self.assertNotIn("private-fixture-marker",out+err)
        r=valid_record();r["schema_version"]=True;self.hold(r)
        r=valid_record();r["expected"][0]["control_expected_result"]="not_detected";self.hold(r)

if __name__ == "__main__":
    unittest.main()
