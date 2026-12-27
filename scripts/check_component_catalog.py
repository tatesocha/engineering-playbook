#!/usr/bin/env python3
"""Validate a component/acceptance catalog offline. Shape is not release evidence."""
from __future__ import annotations

import argparse
import json
import math
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

SCOPES = {"local", "hosted", "browser", "device", "provider", "runtime"}
RUNTIME_SCOPES = {"browser", "device", "provider", "runtime"}
REVISION = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


class Invalid(ValueError):
    pass


def fail(where, message):
    raise Invalid(f"{where}: {message}")


def fields(obj, expected, where):
    if not isinstance(obj, dict) or set(obj) != set(expected.split()):
        fail(where, "missing or unknown fields")


def text(value, where):
    if not isinstance(value, str) or not value.strip() or value.strip() != value or any(ord(c) < 32 for c in value):
        fail(where, "expected nonempty text")
    return value


def revision(value, where):
    if not REVISION.fullmatch(text(value, where)):
        fail(where, "expected immutable hex commit")


def timestamp(value, where):
    try:
        dt = datetime.fromisoformat(text(value, where).replace("Z", "+00:00"))
        if dt.tzinfo is None or "T" not in value:
            raise ValueError
        return dt
    except ValueError:
        fail(where, "expected timezone-aware observation timestamp")


def array(value, where):
    if not isinstance(value, list):
        fail(where, "expected array")
    return value


def ids(value, where):
    entries = [text(v, where) for v in array(value, where)]
    if len(entries) != len(set(entries)):
        fail(where, "duplicate reference")
    return entries


def rows(value, shape, where):
    result = {}
    for item in array(value, where):
        fields(item, shape, where)
        key = text(item["id"], where)
        if key in result:
            fail(where, f"duplicate ID {key}")
        result[key] = item
    return result


def fresh(value, where, as_of, max_age):
    observed = timestamp(value, where)
    if observed > as_of:
        fail(where, "future observation")
    return max_age is None or as_of - observed <= max_age


def observation(item, keys, where, holds, as_of, max_age):
    fields(item, "status " + " ".join(keys) + " hold", where)
    if item["status"] == "unobserved":
        if any(item[key] is not None for key in keys):
            fail(where, "unobserved record must not contain observed identity")
        text(item["hold"], where)
        holds.append(where)
    elif item["status"] == "observed":
        if item["hold"] is not None:
            fail(where, "observed record cannot include unobserved hold")
        for key in keys:
            text(item[key], where)
        revision(item["source_revision"], where)
        if not fresh(item["observed_at"], where, as_of, max_age):
            holds.append(where + "/stale")
    else:
        fail(where, "unknown observation status")


def verify_scope(expected, comps, runtime, reqs):
    """Compare independently supplied expected catalog boundaries, not external evidence."""
    fields(expected, "components", "expected scope")
    inventory = expected["components"]
    if not isinstance(inventory, dict) or set(inventory) != set(comps):
        fail("expected scope", "component inventory mismatch")
    for cid, entry in inventory.items():
        fields(entry, "environments requirements", "expected scope/" + cid)
        if set(ids(entry["environments"], cid)) != set(runtime[cid]):
            fail("expected scope/" + cid, "runtime inventory mismatch")
        req_inventory = entry["requirements"]
        actual = {rid: row for rid, row in reqs.items() if row["component"] == cid}
        if not isinstance(req_inventory, dict) or set(req_inventory) != set(actual):
            fail("expected scope/" + cid, "requirement inventory mismatch")
        for rid, scopes in req_inventory.items():
            if set(ids(scopes, rid)) != set(ids(actual[rid]["required_scopes"], rid)):
                fail("expected scope/" + rid, "required verification scope mismatch")


def validate(catalog, *, as_of=None, max_age=None, expected_scope=None):
    """Return structural consistency and hold identifiers; never dereference evidence."""
    if as_of is None:
        as_of = datetime.now(timezone.utc)
    if as_of.tzinfo is None:
        fail("as-of", "timezone required")
    fields(catalog, "schema_version components decisions requirements", "catalog")
    if type(catalog["schema_version"]) is not int or catalog["schema_version"] != 1:
        fail("catalog", "unknown schema version")
    holds = []
    comps = rows(catalog["components"], "id owner purpose source build runtimes dependencies", "components")
    if not comps:
        fail("components", "catalog must scope at least one component")
    runtime = {}
    for cid, comp in comps.items():
        text(comp["owner"], cid)
        text(comp["purpose"], cid)
        source = comp["source"]
        fields(source, "repository path revision", cid + "/source")
        text(source["repository"], cid)
        text(source["path"], cid)
        revision(source["revision"], cid)
        for dep in ids(comp["dependencies"], cid):
            if dep not in comps or dep == cid:
                fail(cid, "missing or self dependency")
        build = comp["build"]
        observation(build, ("source_revision", "artifact_ref", "evidence_ref", "observed_at"), cid + "/build", holds, as_of, max_age)
        if build["status"] == "observed" and build["source_revision"] != source["revision"]:
            holds.append(cid + "/build-drift")
        envs = {}
        for raw in array(comp["runtimes"], cid):
            fields(raw, "environment status source_revision artifact_ref runtime_ref evidence_ref observed_at hold", cid)
            env = text(raw["environment"], cid)
            if env in envs:
                fail(cid, "duplicate environment")
            row = {k: v for k, v in raw.items() if k != "environment"}
            observation(row, ("source_revision", "artifact_ref", "runtime_ref", "evidence_ref", "observed_at"),
                        cid + "/" + env, holds, as_of, max_age)
            if row["status"] == "observed" and (row["source_revision"] != source["revision"] or
                    build["status"] != "observed" or build["artifact_ref"] != row["artifact_ref"] or
                    build["source_revision"] != row["source_revision"]):
                holds.append(cid + "/" + env + "/drift")
            envs[env] = row
        runtime[cid] = envs
        if not envs:
            holds.append(cid + "/runtime-not-declared")
    decisions = rows(catalog["decisions"], "id component record_ref status supersedes", "decisions")
    successors = {}
    for did, row in decisions.items():
        if row["component"] not in comps or row["status"] not in {"proposed", "accepted", "superseded"}:
            fail(did, "unknown component or status")
        text(row["record_ref"], did)
        if row["status"] == "proposed":
            holds.append(did)
        for old in ids(row["supersedes"], did):
            if (old not in decisions or old == did or row["status"] == "proposed" or
                    decisions[old]["status"] != "superseded" or decisions[old]["component"] != row["component"] or
                    old in successors):
                fail(did, "invalid or ambiguous supersession")
            successors[old] = did
    for did, row in decisions.items():
        if (row["status"] == "superseded") != (did in successors):
            fail(did, "superseded decision must have exactly one successor")
        chain = set()
        cursor = did
        while cursor in successors:
            if cursor in chain:
                fail(did, "supersession cycle")
            chain.add(cursor)
            cursor = successors[cursor]
        if row["status"] == "superseded" and decisions[cursor]["status"] != "accepted":
            fail(did, "supersession must terminate in accepted decision")
    reqs = rows(catalog["requirements"], "id component requirement acceptance decision_ids required_scopes status hold tests", "requirements")
    if expected_scope is not None:
        verify_scope(expected_scope, comps, runtime, reqs)
    for rid, row in reqs.items():
        cid = row["component"]
        if cid not in comps:
            fail(rid, "unknown component")
        text(row["requirement"], rid)
        text(row["acceptance"], rid)
        linked = ids(row["decision_ids"], rid)
        if any(d not in decisions or decisions[d]["component"] != cid for d in linked):
            fail(rid, "unknown or cross-component decision")
        required = set(ids(row["required_scopes"], rid))
        if not required or not required <= SCOPES:
            fail(rid, "missing or unknown scope")
        passed = set()
        all_pass = True
        seen = set()
        source_rev = comps[cid]["source"]["revision"]
        build = comps[cid]["build"]
        for test in array(row["tests"], rid):
            fields(test, "test_ref scope result evidence_ref source_revision artifact_ref environment runtime_ref observed_at", rid)
            key = (text(test["test_ref"], rid), text(test["scope"], rid), test["environment"])
            if key[1] not in SCOPES or (key[2] is not None and not isinstance(key[2], str)):
                fail(rid, "unknown test scope or environment")
            if key in seen:
                fail(rid, "duplicate test identity")
            seen.add(key)
            if test["result"] not in {"pass", "fail", "skip", "not_run"}:
                fail(rid, "unknown result")
            if test["result"] == "not_run":
                if any(test[k] is not None for k in ("evidence_ref", "source_revision", "artifact_ref", "environment", "runtime_ref", "observed_at")):
                    fail(rid, "not-run test cannot claim observed evidence")
                all_pass = False
                continue
            text(test["evidence_ref"], rid)
            revision(test["source_revision"], rid)
            test_fresh = fresh(test["observed_at"], rid, as_of, max_age)
            if key[1] in RUNTIME_SCOPES:
                env = text(test["environment"], rid)
                observed = runtime[cid].get(env)
                text(test["artifact_ref"], rid)
                text(test["runtime_ref"], rid)
                if observed is None:
                    fail(rid, "test names undeclared runtime")
                current = (observed["status"] == "observed" and build["status"] == "observed" and
                           test["artifact_ref"] == observed["artifact_ref"] == build["artifact_ref"] and
                           test["runtime_ref"] == observed["runtime_ref"] and
                           test["source_revision"] == observed["source_revision"] == build["source_revision"] == source_rev and
                           fresh(observed["observed_at"], rid, as_of, max_age) and
                           fresh(build["observed_at"], rid, as_of, max_age))
            else:
                if test["environment"] is not None or test["runtime_ref"] is not None:
                    fail(rid, "local or hosted test cannot claim runtime scope")
                if test["artifact_ref"] is not None:
                    text(test["artifact_ref"], rid)
                current = (test["source_revision"] == source_rev and
                           (test["artifact_ref"] is None or (build["status"] == "observed" and
                            build["artifact_ref"] == test["artifact_ref"] and build["source_revision"] == source_rev)))
            if test["result"] == "pass" and current and test_fresh:
                passed.add(test["scope"])
            else:
                all_pass = False
        eligible = all_pass and required <= passed and all(decisions[d]["status"] == "accepted" for d in linked)
        if row["status"] == "verified":
            if row["hold"] is not None or not eligible:
                fail(rid, "verified without current passing evidence for every required scope and accepted decisions")
        elif row["status"] == "hold":
            text(row["hold"], rid)
            holds.append(rid)
        else:
            fail(rid, "unknown requirement status")
    traced = {row["component"] for row in reqs.values()}
    holds.extend(cid + "/acceptance-not-declared" for cid in comps if cid not in traced)
    return holds


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            fail("JSON", "duplicate key")
        result[key] = value
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--require-ready", action="store_true",
                        help="consistency gate only; requires expected inventory and observation age limit")
    parser.add_argument("--expected-scope", type=Path, help="independently frozen expected component/runtime/requirement scope JSON")
    parser.add_argument("--max-age-hours", type=float, help="maximum elapsed age of observations (owner-selected scope policy)")
    parser.add_argument("--as-of", help="explicit timezone-aware reference time for reproducible checking; defaults to UTC now")
    args = parser.parse_args(argv)
    try:
        if args.require_ready and (args.expected_scope is None or args.max_age_hours is None):
            fail("readiness consistency", "expected scope and max observation age are required")
        age = args.max_age_hours
        if age is not None and (not math.isfinite(age) or age <= 0 or age > 24 * 365):
            fail("max-age-hours", "expected positive finite policy up to 365 days")
        now = datetime.now(timezone.utc)
        as_of = timestamp(args.as_of, "as-of") if args.as_of is not None else now
        if as_of > now:
            fail("as-of", "future reference time")
        def read_json(path):
            return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=no_duplicates,
                              parse_constant=lambda _: fail("JSON", "non-finite number"))
        catalog = read_json(args.catalog)
        expected = read_json(args.expected_scope) if args.expected_scope is not None else None
        if args.expected_scope is not None and not isinstance(expected, dict):
            fail("expected scope", "expected inventory object")
        holds = validate(catalog, as_of=as_of, max_age=timedelta(hours=age) if age is not None else None,
                         expected_scope=expected)
    except (OSError, UnicodeError, ValueError, TypeError) as exc:
        print(f"INVALID: {exc}")
        return 1
    print(f"STRUCTURALLY VALID: {len(catalog['components'])} components; {len(holds)} holds; no evidence verified")
    for reason in holds:
        print(f"HOLD: {reason}")
    if args.require_ready and not holds:
        print("Declared scope and freshness consistent; not independently attested release readiness")
    return int(args.require_ready and bool(holds))


if __name__ == "__main__":
    raise SystemExit(main())
