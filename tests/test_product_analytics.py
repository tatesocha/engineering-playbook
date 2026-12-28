import copy
import datetime as dt
import hashlib
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
CLI = ROOT / "scripts/check_product_analytics.py"

def sample():
    return {
        "plan": {
            "schema_version": 1, "scope": "local_synthetic", "owner_ref": "owner-a",
            "purpose_ref": "decision-a", "source_revision": "a"*40, "source_ref": "source-a",
            "cut_utc": "2026-01-10T00:00:00Z", "planned_at_utc": "2026-01-11T00:00:00Z",
            "rows": [{"id": "cohort-a", "unit": "person_first_trial",
                      "window_start_utc": "2026-01-01T00:00:00Z",
                      "window_end_utc": "2026-01-09T00:00:00Z",
                      "maturity_age_seconds": 2*86400, "minimum_mature": 4,
                      "transaction_source": "subscription_ledger"}]},
        "collected_at_utc": "2026-01-11T00:01:00Z",
        "rows": [{"id": "cohort-a", "cut_utc": "2026-01-10T00:00:00Z",
                  "mature_before_utc": "2026-01-08T00:00:00Z",
                  "enrolled": 10, "immature": 4, "mature": 6, "paid": 2,
                  "unpaid": 4, "billing_retry": 0, "unknown": 0, "cohort_source_units": 10,
                  "transaction_paid_mature_units": 2, "cohort_receipt_ref": "cohort-aggregate-a",
                  "transaction_receipt_ref": "transaction-aggregate-a"}]}

def pin(plan):
    plan = copy.deepcopy(plan)
    plan["rows"].sort(key=lambda r: r["id"])
    return hashlib.sha256(json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                                     allow_nan=False).encode("utf-8")).hexdigest()

class ProductAnalyticsCLI(unittest.TestCase):
    def call(self, obj=None, *, raw=None, expected=None, mode="verify"):
        with tempfile.TemporaryDirectory() as root:
            f = pathlib.Path(root)/"fixture.json"
            f.write_text(raw if raw is not None else json.dumps(obj), encoding="utf-8")
            before = f.read_bytes()
            cmd = [sys.executable, "-I", str(CLI)]
            if mode == "digest":
                cmd += ["--plan-digest", str(f)]
            elif mode == "missing":
                cmd += [str(f)]
            else:
                cmd += ["--expected-plan-sha256", pin(sample()["plan"]) if expected is None else expected,
                        str(f)]
            p = subprocess.run(cmd, capture_output=True, text=True)
            self.assertEqual(f.read_bytes(), before)
            self.assertEqual(p.stderr, "")
            return p.returncode, p.stdout.strip()

    def assert_hold(self, rec, reason, **kwargs):
        self.assertEqual(self.call(rec, **kwargs), (2, "HOLD: " + reason))

    def test_valid_and_independent_digest(self):
        rec = sample()
        self.assertEqual(self.call(rec["plan"], mode="digest"), (0,"PLAN_SHA256: "+pin(rec["plan"])))
        self.assertEqual(self.call(rec), (0,"RECORD_CONSISTENT: SUPPLIED_AGGREGATES_ONLY"))
        self.assert_hold(rec,"INDEPENDENT_PLAN_REQUIRED",mode="missing")
        self.assert_hold(rec,"EXPECTED_PLAN_SHA256_MISMATCH",expected="0"*64)
        self.assert_hold(rec,"INVALID_FIELDS",mode="digest")

    def test_reconciliation_and_unit(self):
        for key,reason in (("transaction_paid_mature_units","TRANSACTION_RECONCILIATION_MISMATCH"),
                           ("cohort_source_units","COHORT_SOURCE_MISMATCH")):
            rec = sample(); rec["rows"][0][key] += 1
            self.assert_hold(rec,reason)
        rec=sample(); rec["plan"]["rows"][0]["transaction_source"]="client_purchase_event"
        self.assert_hold(rec,"INVALID_TRANSACTION_SOURCE",expected=pin(rec["plan"]))
        rec=sample(); rec["plan"]["rows"][0]["unit"]="impression"
        self.assert_hold(rec,"INVALID_UNIT",expected=pin(rec["plan"]))
        rec=sample(); rec["rows"][0]["transaction_receipt_ref"]=rec["rows"][0]["cohort_receipt_ref"]
        self.assert_hold(rec,"SOURCE_RECEIPTS_NOT_DISTINCT")

    def test_count_partition_and_insufficient(self):
        for field in ("enrolled","immature","mature","paid","unpaid","billing_retry","unknown"):
            rec=sample(); rec["rows"][0][field]+=1
            self.assert_hold(rec,"COUNT_PARTITION_MISMATCH")
        for field in ("billing_retry","unknown"):
            rec=sample();rec["rows"][0]["unpaid"]-=1;rec["rows"][0][field]+=1
            self.assertEqual(self.call(rec),(2,"INSUFFICIENT_EVIDENCE: COHORT_MATURITY_OR_UNRESOLVED_OUTCOMES"))
        rec=sample(); rec["plan"]["rows"][0]["minimum_mature"]=7
        self.assertEqual(self.call(rec,expected=pin(rec["plan"])),
                         (2,"INSUFFICIENT_EVIDENCE: COHORT_MATURITY_OR_UNRESOLVED_OUTCOMES"))
        for v in (True,-1,1.1,None,10**16):
            rec=sample(); rec["rows"][0]["paid"]=v
            self.assert_hold(rec,"INVALID_COUNT")

    def test_maturity_extremes_and_cut(self):
        rec=sample(); rec["rows"][0]["mature_before_utc"]="2026-01-08T00:00:01Z"
        self.assert_hold(rec,"MATURITY_CUTOFF_MISMATCH")
        rec=sample();rec["rows"][0]["cut_utc"]="2026-01-11T00:00:00Z"
        self.assert_hold(rec,"DATA_CUT_MISMATCH")
        rec=sample();rec["collected_at_utc"]="2026-01-10T23:59:59Z"
        self.assert_hold(rec,"INVALID_COLLECTION_TIME")
        rec=sample(); rec["plan"]["rows"][0]["window_end_utc"]="2026-01-08T00:00:00Z"
        self.assert_hold(rec,"MATURITY_PARTITION_MISMATCH",expected=pin(rec["plan"]))
        rec=sample(); rec["plan"]["rows"][0]["window_start_utc"]="2026-01-08T00:00:00Z"
        self.assert_hold(rec,"MATURITY_PARTITION_MISMATCH",expected=pin(rec["plan"]))
        rec["rows"][0].update(mature=0,immature=10,paid=0,unpaid=0,transaction_paid_mature_units=0)
        self.assertEqual(self.call(rec,expected=pin(rec["plan"])),
                         (2,"INSUFFICIENT_EVIDENCE: COHORT_MATURITY_OR_UNRESOLVED_OUTCOMES"))

    def test_plan_inventory_and_pinning(self):
        for field,value in (("minimum_mature",1),("maturity_age_seconds",86400),
                            ("window_start_utc","2026-01-02T00:00:00Z"),
                            ("unit","eligible_trial")):
            rec=sample(); rec["plan"]["rows"][0][field]=value
            self.assert_hold(rec,"EXPECTED_PLAN_SHA256_MISMATCH")
        rec=sample(); rec["rows"].append(copy.deepcopy(rec["rows"][0]))
        self.assert_hold(rec,"DUPLICATE_ROW")
        rec=sample(); rec["rows"][0]["id"]="other"
        self.assert_hold(rec,"REQUIRED_COHORT_MISMATCH")
        rec=sample(); more=copy.deepcopy(rec["plan"]["rows"][0]); more["id"]="cohort-b"
        rec["plan"]["rows"].append(more); obs=copy.deepcopy(rec["rows"][0]); obs["id"]="cohort-b"
        obs["cohort_receipt_ref"]="cohort-aggregate-b";obs["transaction_receipt_ref"]="transaction-aggregate-b"
        rec["rows"].append(obs);expected=pin(rec["plan"])
        rec["plan"]["rows"].reverse(); rec["rows"].reverse()
        self.assertEqual(self.call(rec,expected=expected)[0],0)
        rec["rows"].pop(); rec["plan"]["rows"].pop()
        self.assert_hold(rec,"EXPECTED_PLAN_SHA256_MISMATCH",expected=expected)

    def test_partition_property(self):
        # Every integer partition of a bounded synthetic mature cohort; keep the run offline.
        for n in range(7):
            for paid in range(n+1):
                for unresolved in (0,n-paid):
                    rec=sample()
                    rec["rows"][0].update(mature=n,immature=10-n,paid=paid,unpaid=n-paid-unresolved,
                                        unknown=unresolved,transaction_paid_mature_units=paid)
                    want=0 if n>=4 and unresolved==0 else 2
                    self.assertEqual(self.call(rec)[0],want)

    def test_reject_unexpected_payloads_without_echo(self):
        rec=sample();rec["rows"][0]["person_id"]="fictional-sensitive-marker"
        self.assert_hold(rec,"INVALID_FIELDS")
        raw=json.dumps(sample()).replace('"paid": 2','"paid": 2, "paid": 3')
        self.assertEqual(self.call(raw=raw),(2,"HOLD: DUPLICATE_JSON_KEY"))
        rec=sample();rec["plan"]["cut_utc"]="2026-01-10T00:00:00+00:00"
        self.assert_hold(rec,"INVALID_UTC_TIMESTAMP",expected=pin(rec["plan"]))
        template=json.loads((ROOT/"templates/product-analytics-trial-receipt.json").read_text())
        self.assertEqual(self.call(template)[0],2)

if __name__ == "__main__":
    unittest.main()
