"""Validate a local metadata-only handoff; never grant authority or act."""
import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

LIMIT = 1_000_000
TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,79}")
HEX = re.compile(r"[a-f0-9]{64}")
REV = re.compile(r"(?:[a-f0-9]{40}|[a-f0-9]{64})")
UTC = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
SCHEMA = "engineering.checkpoint-ledger/v1"
FIELDS = {"checkpoint_id", "supersedes", "owner_id", "source_revision",
          "input_evidence_sha256", "created_at", "expires_at", "state",
          "next_step_code", "blocker_code", "evidence_refs", "prior_approval_refs"}
STATES = {"READY", "IN_PROGRESS", "BLOCKED", "COMPLETE"}


def require(condition):
    if not condition:
        raise ValueError("invalid ledger")


def matches(pattern, value):
    return type(value) is str and pattern.fullmatch(value) is not None


def timestamp(value):
    require(matches(UTC, value))
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result


def identifiers(value):
    require(type(value) is list and all(matches(TOKEN, x) for x in value))
    require(len(set(value)) == len(value))


def check(raw, args):
    require(matches(HEX, args.ledger_sha256) and sha256(raw).hexdigest() == args.ledger_sha256)
    require(matches(TOKEN, args.work_id) and matches(TOKEN, args.owner_id))
    require(matches(REV, args.source_revision) and matches(HEX, args.input_evidence_sha256))
    now = timestamp(args.as_of)
    ledger = json.loads(raw.decode("utf-8"), object_pairs_hook=unique_object)
    require(type(ledger) is dict and set(ledger) == {"schema", "work_id", "checkpoints"})
    require(ledger["schema"] == SCHEMA and matches(TOKEN, ledger["work_id"]))
    records = ledger["checkpoints"]
    require(type(records) is list and 1 <= len(records) <= 1000)
    ids, previous, previous_time = set(), None, None
    for row in records:
        require(type(row) is dict and set(row) == FIELDS)
        ident = row["checkpoint_id"]
        require(matches(TOKEN, ident) and ident not in ids and row["supersedes"] == previous)
        require(matches(TOKEN, row["owner_id"]) and matches(REV, row["source_revision"]))
        require(matches(HEX, row["input_evidence_sha256"]))
        created, expires = timestamp(row["created_at"]), timestamp(row["expires_at"])
        require(created < expires and (previous_time is None or created > previous_time))
        state = row["state"]
        require(type(state) is str and state in STATES)
        require(row["next_step_code"] is None if state == "COMPLETE" else matches(TOKEN, row["next_step_code"]))
        require(matches(TOKEN, row["blocker_code"]) if state == "BLOCKED" else row["blocker_code"] is None)
        identifiers(row["evidence_refs"])
        identifiers(row["prior_approval_refs"])
        ids.add(ident)
        previous, previous_time = ident, created
    latest = records[-1]
    if ledger["work_id"] != args.work_id or latest["owner_id"] != args.owner_id:
        return "HOLD_IDENTITY"
    if latest["source_revision"] != args.source_revision or latest["input_evidence_sha256"] != args.input_evidence_sha256:
        return "HOLD_SOURCE_CHANGED"
    if not timestamp(latest["created_at"]) <= now < timestamp(latest["expires_at"]):
        return "HOLD_TIME"
    if latest["state"] in ("BLOCKED", "COMPLETE"):
        return "HOLD_NOT_RESUMABLE"
    return "HANDOFF_CONTEXT_ONLY"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("ledger", "ledger-sha256", "work-id", "owner-id", "source-revision",
                 "input-evidence-sha256", "as-of"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args(argv)
    result = {"status": "HOLD_INVALID_LEDGER", "authorization": "NONE", "effects": "NONE"}
    try:
        path = Path(args.ledger)
        require(path.is_file())
        with path.open("rb") as source:
            raw = source.read(LIMIT + 1)
        require(len(raw) <= LIMIT)
        result["status"] = check(raw, args)
    except (OSError, ValueError, TypeError, KeyError, RecursionError, OverflowError):
        pass
    print(json.dumps(result, sort_keys=True))
    return 0 if result["status"] == "HANDOFF_CONTEXT_ONLY" else 2


if __name__ == "__main__":
    sys.exit(main())
