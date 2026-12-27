"""Read-only validation of declared, frozen evaluation receipts (Python 3.9+)."""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

SHA = re.compile(r"[0-9a-f]{64}")
MUTATION_STATES = ("killed_by_assertion", "survived", "crash", "timeout", "invalid", "not_run")
REPLAY_STATES = ("passed", "failed", "error", "not_run")
CASE_STATES = ("graded", "held", "error", "skipped")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def pairs(entries):
    result = {}
    for key, value in entries:
        require(key not in result, "duplicate JSON key")
        result[key] = value
    return result


def invalid_constant(_):
    raise ValueError("non-finite JSON number")


def parse(raw):
    return json.loads(raw.decode("utf-8"), object_pairs_hook=pairs, parse_constant=invalid_constant)


def exact(row, fields, where):
    require(isinstance(row, dict) and set(row) == set(fields.split()), f"{where}: missing or unexpected fields")


def text(value, where):
    require(isinstance(value, str) and value.strip() == value and bool(value)
            and all(c.isprintable() for c in value), f"{where}: invalid text")
    return value


def digest(value, where):
    require(isinstance(value, str) and SHA.fullmatch(value), f"{where}: invalid SHA-256")
    return value


def index(rows, fields, where):
    require(isinstance(rows, list), f"{where}: expected list")
    result = {}
    for row in rows:
        exact(row, fields, where)
        key = text(row["id"], where)
        require(key not in result, f"{where}: duplicate ID")
        result[key] = row
    return result


def identifiers(rows, where):
    require(isinstance(rows, list), f"{where}: expected list")
    ids = [text(row, where) for row in rows]
    require(len(set(ids)) == len(ids), f"{where}: duplicate ID")
    return set(ids)


def validate(m, r, sha):
    exact(m, "schema_version evaluation_id grader cases property_replays mutants", "manifest")
    exact(r, "schema_version evaluation_id manifest_sha256 grader cases property_replays mutants", "result")
    for obj in (m, r):
        require(type(obj["schema_version"]) is int and obj["schema_version"] == 1, "unsupported schema")
        text(obj["evaluation_id"], "evaluation ID")
        exact(obj["grader"], "author version", "grader")
        text(obj["grader"]["author"], "grader author")
        text(obj["grader"]["version"], "grader version")
    require(m["evaluation_id"] == r["evaluation_id"], "evaluation ID mismatch")
    require(digest(r["manifest_sha256"], "receipt manifest digest") == sha, "receipt manifest digest mismatch")
    require(m["grader"] == r["grader"], "grader identity/version mismatch")
    cases = index(m["cases"], "id split input_sha256 expected label_author", "manifest cases")
    input_splits = {}
    for row in cases.values():
        require(row["split"] in ("train", "holdout"), "unknown case split")
        input_digest = digest(row["input_sha256"], "case input")
        if input_digest in input_splits:
            require(input_splits[input_digest] == row["split"], "same input digest occurs in train and holdout")
            raise ValueError("duplicate input digest within split; no frozen trial identity")
        input_splits[input_digest] = row["split"]
        text(row["expected"], "expected label")
        author = text(row["label_author"], "label author")
        require(author.casefold() != m["grader"]["author"].casefold(), "label author must differ from grader author")
    require({row["split"] for row in cases.values()} == {"train", "holdout"}, "both named splits required")
    replays = index(m["property_replays"], "id case_id minimized_input_sha256 replay_ref", "manifest replays")
    for row in replays.values():
        require(text(row["case_id"], "replay case ID") in cases, "replay case not frozen")
        digest(row["minimized_input_sha256"], "minimized input")
        text(row["replay_ref"], "replay reference")
    mutants = identifiers(m["mutants"], "manifest mutants")
    observed = index(r["cases"], "id input_sha256 status actual", "result cases")
    replay_results = index(r["property_replays"], "id minimized_input_sha256 status", "result replays")
    mutation_results = index(r["mutants"], "id outcome", "result mutants")
    problems = []
    def compare(expected, actual, kind):
        missing, extra = sorted(set(expected) - set(actual)), sorted(set(actual) - set(expected))
        if missing or extra:
            problems.append({"collection": kind, "missing_ids": missing, "extra_ids": extra})
    compare(cases, observed, "cases")
    compare(replays, replay_results, "property_replays")
    compare(mutants, mutation_results, "mutants")
    splits = {split: {k: 0 for k in ("expected", "correct", "incorrect", "held", "error", "skipped", "missing")}
              for split in ("train", "holdout")}
    for key, row in cases.items():
        count = splits[row["split"]]
        count["expected"] += 1
        actual = observed.get(key)
        if actual is None:
            count["missing"] += 1
            continue
        require(digest(actual["input_sha256"], "observed input") == row["input_sha256"], "observed input digest mismatch")
        require(actual["status"] in CASE_STATES, "unknown case outcome")
        if actual["status"] == "graded":
            label = text(actual["actual"], "observed label")
            count["correct" if label == row["expected"] else "incorrect"] += 1
        else:
            require(actual["actual"] is None, "ungraded case must have null actual label")
            count[actual["status"]] += 1
    replay_counts = dict.fromkeys(("expected", "missing", *REPLAY_STATES), 0)
    replay_counts["expected"] = len(replays)
    for key, row in replays.items():
        actual = replay_results.get(key)
        if actual is None:
            replay_counts["missing"] += 1
            continue
        require(digest(actual["minimized_input_sha256"], "replay input") == row["minimized_input_sha256"], "replay digest mismatch")
        require(actual["status"] in REPLAY_STATES, "unknown replay outcome")
        replay_counts[actual["status"]] += 1
    mutation_counts = dict.fromkeys(("expected", "missing", *MUTATION_STATES), 0)
    mutation_counts["expected"] = len(mutants)
    for key in mutants:
        actual = mutation_results.get(key)
        if actual is None:
            mutation_counts["missing"] += 1
            continue
        require(actual["outcome"] in MUTATION_STATES, "unknown mutation outcome")
        mutation_counts[actual["outcome"]] += 1
    complete = (not problems and all(c["correct"] == c["expected"] for c in splits.values())
                and replay_counts["passed"] == replay_counts["expected"]
                and mutation_counts["killed_by_assertion"] == mutation_counts["expected"])
    return {"status": "COMPLETE" if complete else "HOLD",
            "evaluation_id": m["evaluation_id"], "manifest_sha256": sha, "grader": m["grader"],
            "splits": splits, "replays": replay_counts, "mutations": mutation_counts,
            "id_discrepancies": problems, "release_authorized": False,
            "scope": "Declared receipt consistency only; does not execute grader, authenticate labels, verify input bytes or authorize release."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--expected-manifest-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        raw = args.manifest.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        require(sha == digest(args.expected_manifest_sha256, "frozen manifest digest"), "frozen manifest digest mismatch")
        output = validate(parse(raw), parse(args.results.read_bytes()), sha)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        output = {"status": "HOLD", "release_authorized": False, "reason": str(exc)}
    print(json.dumps(output, sort_keys=True))
    return 0 if output["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    sys.exit(main())
