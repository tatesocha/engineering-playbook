#!/usr/bin/env python3
"""Offline aggregate trial-receipt consistency only; never reads a live source."""
import datetime as dt
import hashlib
import hmac
import json
import pathlib
import re
import sys

PLAN = {"schema_version", "scope", "owner_ref", "purpose_ref", "source_revision", "source_ref",
        "cut_utc", "planned_at_utc", "rows"}
EXPECTED = {"id", "unit", "window_start_utc", "window_end_utc", "maturity_age_seconds",
            "minimum_mature", "transaction_source"}
RECORD = {"plan", "collected_at_utc", "rows"}
OBS = {"id", "cut_utc", "mature_before_utc", "enrolled", "immature", "mature", "paid", "unpaid",
       "billing_retry", "unknown", "cohort_source_units", "transaction_paid_mature_units",
       "cohort_receipt_ref", "transaction_receipt_ref"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
PIN = re.compile(r"[0-9a-f]{64}\Z")
REV = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")

class Hold(ValueError):
    pass

def require(ok, reason):
    if not ok:
        raise Hold(reason)

def keys(obj, expected):
    require(isinstance(obj, dict) and set(obj) == expected, "INVALID_FIELDS")

def token(x):
    require(isinstance(x, str) and TOKEN.fullmatch(x), "INVALID_OPAQUE_REFERENCE")
    return x

def stamp(x):
    require(isinstance(x, str) and TIME.fullmatch(x), "INVALID_UTC_TIMESTAMP")
    try:
        return dt.datetime.fromisoformat(x[:-1] + "+00:00")
    except ValueError:
        raise Hold("INVALID_UTC_TIMESTAMP") from None

def count(x, minimum=0, maximum=10**15):
    require(type(x) is int and minimum <= x <= maximum, "INVALID_COUNT")
    return x

def rows(x, expected):
    require(isinstance(x, list) and x, "MISSING_ROWS")
    result = {}
    for row in x:
        keys(row, expected)
        ident = token(row["id"])
        require(ident not in result, "DUPLICATE_ROW")
        result[ident] = row
    return result

def validate_plan(p):
    keys(p, PLAN)
    require(type(p["schema_version"]) is int and p["schema_version"] == 1, "INVALID_SCHEMA")
    require(p["scope"] in ("local_synthetic", "authorized_aggregate"), "INVALID_SCOPE")
    for field in ("owner_ref", "purpose_ref", "source_ref"):
        token(p[field])
    require(isinstance(p["source_revision"], str) and REV.fullmatch(p["source_revision"]),
            "INVALID_SOURCE_REVISION")
    cut, planned = stamp(p["cut_utc"]), stamp(p["planned_at_utc"])
    expected = rows(p["rows"], EXPECTED)
    for row in expected.values():
        require(row["unit"] in ("eligible_trial", "person_first_trial", "account_first_trial"), "INVALID_UNIT")
        require(row["transaction_source"] in ("subscription_ledger", "store_transaction_receipt",
                                               "server_transaction_ledger"), "INVALID_TRANSACTION_SOURCE")
        start, end = stamp(row["window_start_utc"]), stamp(row["window_end_utc"])
        require(start < end <= cut, "INVALID_COHORT_WINDOW")
        # Bounded integer duration avoids overflow; not a recommended maturity rule.
        age = count(row["maturity_age_seconds"], 1, 366 * 86400 * 10)
        try:
            cut - dt.timedelta(seconds=age)
        except OverflowError:
            raise Hold("INVALID_MATURITY_WINDOW") from None
        count(row["minimum_mature"], 1)
    return cut, planned, expected

def digest(p):
    validate_plan(p)
    data = dict(p, rows=sorted(p["rows"], key=lambda r: r["id"]))
    encoded = json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False,
                         allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()

def validate(rec, pin):
    keys(rec, RECORD)
    require(isinstance(pin, str) and PIN.fullmatch(pin), "INVALID_EXPECTED_PLAN_SHA256")
    plan = rec["plan"]
    require(hmac.compare_digest(digest(plan), pin), "EXPECTED_PLAN_SHA256_MISMATCH")
    cut, planned, expected = validate_plan(plan)
    collected = stamp(rec["collected_at_utc"])
    require(max(cut, planned) <= collected, "INVALID_COLLECTION_TIME")
    observed = rows(rec["rows"], OBS)
    require(expected.keys() == observed.keys(), "REQUIRED_COHORT_MISMATCH")
    insufficient = False
    for ident, exp in expected.items():
        obs = observed[ident]
        require(stamp(obs["cut_utc"]) == cut, "DATA_CUT_MISMATCH")
        before = cut - dt.timedelta(seconds=exp["maturity_age_seconds"])
        require(stamp(obs["mature_before_utc"]) == before, "MATURITY_CUTOFF_MISMATCH")
        enrolled, immature, mature, paid, unpaid, retry, unknown = (
            count(obs[k]) for k in ("enrolled", "immature", "mature", "paid", "unpaid",
                                    "billing_retry", "unknown"))
        require(enrolled == immature + mature and mature == paid + unpaid + retry + unknown,
                "COUNT_PARTITION_MISMATCH")
        start, end = stamp(exp["window_start_utc"]), stamp(exp["window_end_utc"])
        # Eligibility is trial start strictly before maturity cutoff.
        if end <= before:
            require(immature == 0, "MATURITY_PARTITION_MISMATCH")
        if start >= before:
            require(mature == 0, "MATURITY_PARTITION_MISMATCH")
        require(count(obs["cohort_source_units"]) == enrolled, "COHORT_SOURCE_MISMATCH")
        require(count(obs["transaction_paid_mature_units"]) == paid, "TRANSACTION_RECONCILIATION_MISMATCH")
        require(token(obs["cohort_receipt_ref"]) != token(obs["transaction_receipt_ref"]),
                "SOURCE_RECEIPTS_NOT_DISTINCT")
        insufficient |= mature < exp["minimum_mature"] or retry > 0 or unknown > 0
    return insufficient

def unique_object(pairs):
    obj = {}
    for key, value in pairs:
        require(key not in obj, "DUPLICATE_JSON_KEY")
        obj[key] = value
    return obj

def read(path):
    return json.loads(pathlib.Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique_object,
                      parse_constant=lambda _: (_ for _ in ()).throw(Hold("INVALID_JSON_NUMBER")))

def main(args):
    try:
        if len(args) == 2 and args[0] == "--plan-digest":
            print("PLAN_SHA256:", digest(read(args[1])))
            return 0
        require(len(args) == 3 and args[0] == "--expected-plan-sha256", "INDEPENDENT_PLAN_REQUIRED")
        if validate(read(args[2]), args[1]):
            print("INSUFFICIENT_EVIDENCE: COHORT_MATURITY_OR_UNRESOLVED_OUTCOMES")
            return 2
        print("RECORD_CONSISTENT: SUPPLIED_AGGREGATES_ONLY")
        return 0
    except Hold as exc:
        print("HOLD:", exc)  # controlled reason tokens only
        return 2
    except (OSError, ValueError, TypeError, OverflowError, RecursionError):
        print("HOLD: INVALID_INPUT")
        return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
