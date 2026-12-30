"""Read-only validation of declared, frozen evaluation receipts (Python 3.9+)."""
import argparse
import hashlib
import json
import re
from statistics import median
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


def validate_paired_comparison(m, r, sha):
    """Check opt-in paired trial declarations, never establish real blindness or authority."""
    exact(m, "schema_version comparison_id author arms mechanics_sha256 environment_sha256 model_sha256 rubric_sha256 minimum_candidate_acceptance_ppm max_acceptance_degradation_ppm cases", "paired manifest")
    exact(r, "schema_version comparison_id manifest_sha256 runner parity_review blind_review observations grades", "paired receipt")
    for obj in (m, r):
        require(type(obj["schema_version"]) is int and obj["schema_version"] == 1, "unsupported schema")
        text(obj["comparison_id"], "comparison ID")
    require(m["comparison_id"] == r["comparison_id"], "comparison ID mismatch")
    require(digest(r["manifest_sha256"], "receipt manifest digest") == sha, "receipt manifest digest mismatch")
    author, runner = text(m["author"], "author"), text(r["runner"], "runner")
    exact(m["arms"], "A B", "arms")
    for arm in ("A", "B"):
        digest(m["arms"][arm], "instruction treatment digest")
    require(m["arms"]["A"] != m["arms"]["B"], "arm treatment must differ")
    common = ("mechanics_sha256", "environment_sha256", "model_sha256")
    for field in (*common, "rubric_sha256"):
        digest(m[field], field)
    floor = m["minimum_candidate_acceptance_ppm"]
    delta = m["max_acceptance_degradation_ppm"]
    require(type(floor) is int and 1 <= floor <= 1_000_000, "quality floor required")
    require(type(delta) is int and 0 <= delta <= 1_000_000, "invalid acceptance degradation")
    require(type(m["cases"]) is list and m["cases"], "nonempty frozen cases required")
    expected, planned, task_ids, task_inputs = {}, {"A": 0, "B": 0}, set(), set()
    for case in m["cases"]:
        exact(case, "case_id input_sha256 orders", "paired case")
        cid = text(case["case_id"], "case ID")
        inp = digest(case["input_sha256"], "case input")
        require(cid not in task_ids and inp not in task_inputs, "duplicate frozen case or input")
        task_ids.add(cid)
        task_inputs.add(inp)
        orders = case["orders"]
        require(type(orders) is list and len(orders) >= 2 and all(o in ("ABBA", "BAAB") for o in orders)
                and orders.count("ABBA") == orders.count("BAAB"), "unbalanced block order")
        for block, pattern in enumerate(orders, 1):
            for slot, arm in enumerate(pattern, 1):
                expected[(cid, block, slot)] = (arm, inp)
                planned[arm] += 1
    require(len(expected) <= 100_000, "trial bound exceeded")
    reasons = []
    def reviewer(review, fields, role):
        if review is None:
            reasons.append(role + " missing")
            return None
        exact(review, fields, role)
        who = text(review["reviewer"], "reviewer")
        require(who.casefold() not in {author.casefold(), runner.casefold()}, role + " not independent")
        text(review["evidence_ref"], "independent review evidence reference")
        return who
    parity_who = reviewer(r["parity_review"], "reviewer evidence_ref status", "parity review")
    if parity_who:
        require(r["parity_review"]["status"] in ("PASS", "FAIL", "HOLD"), "invalid parity status")
        if r["parity_review"]["status"] != "PASS":
            reasons.append("parity review held or failed")
    blind_who = reviewer(r["blind_review"], "reviewer rubric_sha256 evidence_ref leakage_audit", "blinding review")
    if blind_who:
        require(r["blind_review"]["rubric_sha256"] == m["rubric_sha256"], "rubric changed")
        require(r["blind_review"]["leakage_audit"] in ("PASS", "FAIL", "HOLD"), "invalid leakage audit")
        if r["blind_review"]["leakage_audit"] != "PASS":
            reasons.append("blinding leakage audit held or failed")
    if parity_who and blind_who and parity_who.casefold() == blind_who.casefold():
        reasons.append("parity reviewer and blinded grader not distinct")
    require(type(r["observations"]) is list and type(r["grades"]) is list, "invalid observed collections")
    observed, by_blind, reset_refs = {}, {}, set()
    for o in r["observations"]:
        exact(o, "case_id block slot arm arm_sha256 input_sha256 mechanics_sha256 environment_sha256 model_sha256 reset_ref artifact_sha256 blind_id elapsed_ms cost_cents status", "observation")
        require(type(o["block"]) is int and type(o["slot"]) is int, "invalid trial identity")
        key = (text(o["case_id"], "case ID"), o["block"], o["slot"])
        require(key in expected and key not in observed, "unexpected or duplicate trial")
        arm, inp = expected[key]
        require(o["arm"] == arm and o["arm_sha256"] == m["arms"][arm] and o["input_sha256"] == inp, "arm/input substitution")
        require(all(o[field] == m[field] for field in common), "comparison conditions changed")
        reset = text(o["reset_ref"], "reset evidence")
        require(reset not in reset_refs, "duplicate reset receipt")
        reset_refs.add(reset)
        blind = digest(o["blind_id"], "opaque artifact ID")
        require(blind not in by_blind, "duplicate artifact ID")
        status = o["status"]
        require(status in ("OBSERVED", "HELD", "FAILED", "NOT_RUN"), "unknown observation status")
        for field in ("cost_cents", "elapsed_ms"):
            require(o[field] is None or type(o[field]) is int and 0 <= o[field] <= 2**53 - 1, "invalid measurement")
        if status == "OBSERVED":
            digest(o["artifact_sha256"], "observed artifact")
            require(type(o["elapsed_ms"]) is int and o["elapsed_ms"] > 0 and type(o["cost_cents"]) is int,
                    "observed timing and cost required")
        else:
            require(o["artifact_sha256"] is None, "unobserved artifact must be null")
            reasons.append("required observation not verified")
        observed[key] = o
        by_blind[blind] = o
    require(list(observed) == [key for key in expected if key in observed], "observed execution order mismatch")
    if len(observed) != len(expected):
        reasons.append("missing planned trials")
    # Check every frozen identifier and every observed reference after collection,
    # including a later artifact. Exact collisions disclose a known identity.
    # Distinct strings are not proof of actual masking or reviewer independence.
    known = {m["comparison_id"], sha, author, runner, *m["arms"], *m["arms"].values(),
             *(m[field] for field in (*common, "rubric_sha256")), *task_ids, *task_inputs, *reset_refs}
    for review in (r["parity_review"], r["blind_review"]):
        if review is not None:
            known.update((review["reviewer"], review["evidence_ref"]))
    known.update(o["artifact_sha256"] for o in observed.values() if o["artifact_sha256"] is not None)
    exposed_blinds = set(by_blind) & {value.casefold() for value in known}
    if exposed_blinds:
        reasons.append("blind identifier collides with known treatment, identity or evidence reference")
    grades = {}
    for g in r["grades"]:
        # No treatment, source revision, or author fields in the grader's grade envelope.
        exact(g, "blind_id acceptance critical_failure artifact_sha256", "blind grade")
        blind = digest(g["blind_id"], "blind ID")
        require(blind in by_blind and blind not in grades, "unknown or duplicate blinded grade")
        o = by_blind[blind]
        require(o["status"] == "OBSERVED" and g["artifact_sha256"] == o["artifact_sha256"], "grade artifact mismatch")
        require(g["acceptance"] in ("PASS", "FAIL", "HOLD") and type(g["critical_failure"]) is bool, "invalid grade")
        if g["acceptance"] == "HOLD" or g["critical_failure"]:
            reasons.append("held quality or critical failure")
        grades[blind] = g
    required_grade_ids = {bid for bid,o in by_blind.items() if o["status"] == "OBSERVED"}
    if required_grade_ids != set(grades):
        reasons.append("missing independent artifact grades")
    # The case is part of the grading context, even if the artifact bytes recur.
    # Preserve distinct trial identities; consistent identical artifacts are valid.
    # A contradictory disposition on the same case and exact bytes cannot support
    # an accepted count until re-adjudicated. Keep all such trials in the denominator.
    artifact_grades = {}
    for blind, g in grades.items():
        o = by_blind[blind]
        key = (o["case_id"], o["artifact_sha256"])
        artifact_grades.setdefault(key, set()).add((g["acceptance"], g["critical_failure"]))
    inconsistent = {key for key, labels in artifact_grades.items() if len(labels) != 1}
    if inconsistent:
        reasons.append("same case and artifact have inconsistent grades")
    accepted = {"A": 0, "B": 0}
    for blind, g in grades.items():
        o = by_blind[blind]
        if (blind not in exposed_blinds and (o["case_id"], o["artifact_sha256"]) not in inconsistent
                and g["acceptance"] == "PASS" and not g["critical_failure"]):
            accepted[o["arm"]] += 1
    # Both denominators are the frozen eligible rows, never a successful subset.
    require(planned["A"] == planned["B"] > 0, "unequal planned denominator")
    n = planned["A"]
    if accepted["B"] * 1_000_000 < n * floor or (accepted["A"] - accepted["B"]) * 1_000_000 > n * delta:
        reasons.append("candidate quality floor or noninferiority failed")
    if not accepted["A"]:
        reasons.append("zero accepted baseline outcomes")
    complete = not reasons
    cost = {"A": None, "B": None}
    paired = None
    if complete:
        # Full observations only. This is descriptive paired arithmetic, not a causal estimator.
        totals = {arm: sum(o["cost_cents"] for o in observed.values() if o["arm"] == arm) for arm in planned}
        cost = {arm: totals[arm] / accepted[arm] if accepted[arm] else None for arm in planned}
        blocks = {}
        for key,o in observed.items():
            block = key[:2]
            times = blocks.setdefault(block, {"A": [], "B": []})
            times[o["arm"]].append(o["elapsed_ms"])
        # Two trials per arm in each block; compare each block, not pooled independent trials.
        per_case = {cid: [] for cid in task_ids}
        for (cid, _),v in blocks.items():
            per_case[cid].append((sum(v["B"]) - sum(v["A"])) / 2)
        paired = median(median(values) for values in per_case.values())
    return {"status": "COMPLETE" if complete else "HOLD", "comparison_id": m["comparison_id"], "manifest_sha256": sha,
            "planned_trials": planned, "accepted_trials": accepted, "observed_trials": len(observed),
            "graded_trials": len(grades), "median_within_block_delta_ms": paired, "latency_aggregation": "median_across_cases_of_within_case_block_medians", "cost_per_accepted_cents": cost,
            "reasons": sorted(set(reasons)), "release_authorized": False, "blindness_authenticated": False,
            "independence_authenticated": False,
            "scope": "Declared paired receipt consistency only. Does not execute trials, verify code parity, authenticate blindness/independence, prove lift, or authorize action."}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("--expected-manifest-sha256", required=True)
    parser.add_argument("--paired-comparison", action="store_true", help="Check declared frozen paired instruction comparison; legacy mode unchanged")
    args = parser.parse_args(argv)
    try:
        raw = args.manifest.read_bytes()
        sha = hashlib.sha256(raw).hexdigest()
        require(sha == digest(args.expected_manifest_sha256, "frozen manifest digest"), "frozen manifest digest mismatch")
        check = validate_paired_comparison if args.paired_comparison else validate
        output = check(parse(raw), parse(args.results.read_bytes()), sha)
    except (OSError, ValueError, TypeError, KeyError, RecursionError) as exc:
        output = {"status": "HOLD", "release_authorized": False, "reason": str(exc)}
    print(json.dumps(output, sort_keys=True))
    return 0 if output["status"] == "COMPLETE" else 2


if __name__ == "__main__":
    sys.exit(main())
