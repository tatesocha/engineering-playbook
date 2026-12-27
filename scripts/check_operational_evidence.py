#!/usr/bin/env python3
"""Validate an offline aggregate record. Never fetch or authenticate a receipt."""

import datetime as dt
import hashlib
import hmac
import json
import math
import pathlib
import re
import sys

TOP = {"schema_version", "scope", "owner_ref", "next_gate_ref", "planned_at", "checked_at",
       "window_start", "window_end", "expected_release", "observed_release",
       "expected_environment", "observed_environment", "release_evidence_ref",
       "expected", "observed", "controls"}
PLAN = {"schema_version", "scope", "owner_ref", "next_gate_ref", "planned_at",
        "window_start", "window_end", "expected_release", "expected_environment", "expected"}
EXPECTED = {"id", "metric", "unit", "operator", "threshold", "min_samples", "max_age_seconds",
            "max_delay_seconds", "control_expected_result"}
OBSERVED = {"id", "metric", "unit", "release", "environment", "value", "numerator", "samples",
            "observed_at", "recorded_at", "evidence_ref"}
CONTROL = {"id", "scope", "expected_result", "result", "release", "observed_at", "evidence_ref"}
TEST_SCOPES = {"local_synthetic", "isolated_authorized"}
SCOPES = TEST_SCOPES | {"release_observation"}
UNITS = {"ratio", "ms", "seconds", "count", "bytes"}
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}\Z")
SHA = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")
PLAN_SHA = re.compile(r"[0-9a-f]{64}\Z")
TIME = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z\Z")


class Hold(ValueError):
    """Expected fail-closed validation result; never echo arbitrary input values."""


def require(condition, reason):
    if not condition:
        raise Hold(reason)


def keys(obj, wanted):
    require(isinstance(obj, dict) and set(obj) == wanted, "INVALID_FIELDS")


def token(value):
    require(isinstance(value, str) and TOKEN.fullmatch(value) is not None, "MISSING_OR_INVALID_REFERENCE")
    return value


def sha(value):
    require(isinstance(value, str) and SHA.fullmatch(value) is not None, "MISSING_RELEASE_IDENTITY")
    return value


def time(value):
    require(isinstance(value, str) and TIME.fullmatch(value) is not None, "MISSING_OR_INVALID_TIMESTAMP")
    try:
        return dt.datetime.fromisoformat(value[:-1] + "+00:00")
    except ValueError:
        raise Hold("INVALID_TIMESTAMP") from None


def number(value):
    # Bound integers before float conversion; booleans are not numbers.
    require(type(value) in (int, float) and 0 <= value <= 10**15 and math.isfinite(value),
            "INVALID_MEASUREMENT")
    return value


def integer(value, min_value=0):
    require(type(value) is int and min_value <= value <= 10**15, "INVALID_COUNT")
    return value


def unique_rows(value, wanted):
    require(isinstance(value, list) and bool(value), "MISSING_REQUIRED_ROWS")
    rows = {}
    for row in value:
        keys(row, wanted)
        ident = token(row["id"])
        require(ident not in rows, "DUPLICATE_REQUIRED_ROW")
        rows[ident] = row
    return rows


def validate_plan(plan):
    keys(plan, PLAN)
    require(type(plan["schema_version"]) is int and plan["schema_version"] == 1,
            "INVALID_SCHEMA_VERSION")
    require(isinstance(plan["scope"], str) and plan["scope"] in SCOPES, "INVALID_SCOPE")
    for key in ("owner_ref", "next_gate_ref"):
        token(plan[key])
    planned, start, end = (time(plan[k]) for k in ("planned_at", "window_start", "window_end"))
    require(planned <= start < end, "INVALID_PLANNED_OR_OBSERVATION_WINDOW")
    release = sha(plan["expected_release"])
    environment = token(plan["expected_environment"])
    expected = unique_rows(plan["expected"], EXPECTED)
    for exp in expected.values():
        token(exp["metric"])
        unit = exp["unit"]
        require(isinstance(unit, str) and unit in UNITS, "INVALID_UNIT")
        require(exp["operator"] in ("ge", "le"), "INVALID_THRESHOLD_OPERATOR")
        threshold = number(exp["threshold"])
        require(unit != "ratio" or threshold <= 1, "INVALID_RATIO_THRESHOLD")
        integer(exp["min_samples"], 1)
        integer(exp["max_age_seconds"], 1)
        integer(exp["max_delay_seconds"])
        require(exp["control_expected_result"] == "detected", "INVALID_EXPECTED_CONTROL")
    return planned, start, end, release, environment, expected


def plan_digest(plan):
    validate_plan(plan)
    # Canonical JSON: keys sorted, expected rows by stable unique ID,
    # compact separators, UTF-8, exact JSON numeric types, no trailing newline.
    normalized = dict(plan, expected=sorted(plan["expected"], key=lambda row: row["id"]))
    serialized = json.dumps(normalized, sort_keys=True, separators=(",", ":"),
                            ensure_ascii=False, allow_nan=False).encode("utf-8")
    return hashlib.sha256(serialized).hexdigest()


def validate(record, independent_digest):
    keys(record, TOP)
    require(isinstance(independent_digest, str) and PLAN_SHA.fullmatch(independent_digest) is not None,
            "MISSING_OR_INVALID_EXPECTED_PLAN_SHA256")
    plan = {key: record[key] for key in PLAN}
    require(hmac.compare_digest(plan_digest(plan), independent_digest), "EXPECTED_PLAN_SHA256_MISMATCH")
    planned, start, end, release, environment, expected = validate_plan(plan)
    checked = time(record["checked_at"])
    require(end <= checked, "INVALID_PLANNED_OR_OBSERVATION_WINDOW")
    token(record["release_evidence_ref"])
    require(sha(record["observed_release"]) == release, "RELEASE_MISMATCH")
    require(token(record["observed_environment"]) == environment, "ENVIRONMENT_MISMATCH")
    observed = unique_rows(record["observed"], OBSERVED)
    controls = unique_rows(record["controls"], CONTROL)
    require(expected.keys() == observed.keys() == controls.keys(), "REQUIRED_SIGNAL_OR_CONTROL_MISMATCH")
    # Controls must cite separate receipt rows. A batch may carry several
    # observations or controls, but each control has its own opaque row reference.
    positive_refs = {token(record["release_evidence_ref"])}
    positive_refs.update(token(row["evidence_ref"]) for row in observed.values())
    control_refs = set()
    for row in controls.values():
        ref = token(row["evidence_ref"])
        require(ref not in positive_refs and ref not in control_refs, "CONTROL_RECEIPT_NOT_DISTINCT")
        control_refs.add(ref)


    for ident, exp in expected.items():
        obs = observed[ident]
        control = controls[ident]
        metric = token(exp["metric"])
        unit = exp["unit"]
        require(isinstance(unit, str) and unit in UNITS, "INVALID_UNIT")
        require(exp["operator"] in ("ge", "le"), "INVALID_THRESHOLD_OPERATOR")
        threshold = number(exp["threshold"])
        require(unit != "ratio" or threshold <= 1, "INVALID_RATIO_THRESHOLD")
        minimum = integer(exp["min_samples"], 1)
        max_age = integer(exp["max_age_seconds"], 1)
        max_delay = integer(exp["max_delay_seconds"])
        require(obs["metric"] == metric and obs["unit"] == unit, "METRIC_OR_UNIT_MISMATCH")
        require(sha(obs["release"]) == release, "SIGNAL_RELEASE_MISMATCH")
        require(token(obs["environment"]) == environment, "SIGNAL_ENVIRONMENT_MISMATCH")
        token(obs["evidence_ref"])
        samples = integer(obs["samples"], 1)
        require(samples >= minimum, "INSUFFICIENT_SAMPLES")
        value = number(obs["value"])
        if unit == "ratio":
            numerator = integer(obs["numerator"])
            require(numerator <= samples and value <= 1, "INVALID_RATIO")
            derived = numerator / samples
            require(math.isclose(value, derived, rel_tol=1e-12, abs_tol=1e-12),
                    "RATIO_DENOMINATOR_MISMATCH")
            value = derived
        else:
            require(obs["numerator"] is None, "UNEXPECTED_NUMERATOR")
            if unit == "count":
                integer(value)
        require((value >= threshold if exp["operator"] == "ge" else value <= threshold),
                "SIGNAL_OUT_OF_BOUNDS")
        observed_at, recorded_at = time(obs["observed_at"]), time(obs["recorded_at"])
        require(start <= observed_at <= end and observed_at <= recorded_at <= checked,
                "OBSERVATION_TIME_MISMATCH")
        require((recorded_at - observed_at).total_seconds() <= max_delay, "SIGNAL_LATE")
        require((checked - observed_at).total_seconds() <= max_age, "SIGNAL_STALE")
        require(isinstance(control["scope"], str) and control["scope"] in TEST_SCOPES,
                "CONTROL_NOT_ISOLATED")
        require(exp["control_expected_result"] == "detected" and
                control["expected_result"] == exp["control_expected_result"] == control["result"],
                "EXPECTED_FAILURE_NOT_DETECTED")
        require(sha(control["release"]) == release, "CONTROL_RELEASE_MISMATCH")
        require(planned <= time(control["observed_at"]) <= checked, "CONTROL_TIME_MISMATCH")
        token(control["evidence_ref"])
    return len(expected), record["scope"]


def no_duplicate_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "DUPLICATE_JSON_FIELD")
        result[key] = value
    return result


def invalid_constant(_):
    raise Hold("NONFINITE_JSON_NUMBER")


def read_json(path):
    # Local read only, bounded aggregate/plan file; never echo raw values or paths.
    with pathlib.Path(path).open("rb") as fh:
        data = fh.read(1_000_001)
    require(len(data) <= 1_000_000, "RECORD_TOO_LARGE")
    return json.loads(data.decode("utf-8"), object_pairs_hook=no_duplicate_keys,
                      parse_constant=invalid_constant)


def main(argv):
    if len(argv) == 3 and argv[1] == "--plan-digest":
        try:
            print("PLAN_SHA256: " + plan_digest(read_json(argv[2])))
            return 0
        except Hold as error:
            print("HOLD: " + str(error))
            return 2
        except (OSError, UnicodeError, ValueError, TypeError, OverflowError, RecursionError):
            print("HOLD: UNREADABLE_OR_INVALID_PLAN")
            return 2
    if len(argv) != 4 or argv[1] != "--expected-plan-sha256":
        print("HOLD: INDEPENDENT_EXPECTED_PLAN_SHA256_REQUIRED")
        return 2
    try:
        count, scope = validate(read_json(argv[3]), argv[2])
    except Hold as error:
        print("HOLD: " + str(error))
        return 2
    except (OSError, UnicodeError, ValueError, TypeError, OverflowError, RecursionError):
        print("HOLD: UNREADABLE_OR_INVALID_RECORD")
        return 2
    print(f"RECORD_CONSISTENT: {count} required signals; supplied scope={scope}; not release verification")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
