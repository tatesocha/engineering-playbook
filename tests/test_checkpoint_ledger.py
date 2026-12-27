"""Contract tests for metadata-only handoff validator."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "templates/checkpoint-ledger.json"
SCRIPT = ROOT / "scripts/check_checkpoint_ledger.py"


def fixture():
    return json.loads(TEMPLATE.read_text(encoding="utf-8"))


def invoke(value, **overrides):
    raw = value if isinstance(value, bytes) else json.dumps(value).encode()
    args = {"ledger-sha256": sha256(raw).hexdigest(), "work-id": "EXAMPLE-123",
            "owner-id": "owner_demo", "source-revision": "c" * 40,
            "input-evidence-sha256": "d" * 64, "as-of": "2030-01-01T01:00:00Z"}
    args.update(overrides)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "checkpoint.json"
        path.write_bytes(raw)
        command = [sys.executable, "-B", str(SCRIPT), "--ledger", str(path)]
        for key, val in args.items():
            command += ["--" + key, val]
        p = subprocess.run(command, capture_output=True, text=True, timeout=20,
                           cwd=ROOT, env={"PATH": os.environ["PATH"]})
        assert path.read_bytes() == raw
        return p.returncode, json.loads(p.stdout)


class CheckpointTests(unittest.TestCase):
    def expect(self, value, status, **overrides):
        rc, result = invoke(value, **overrides)
        self.assertEqual(result, {"status": status, "authorization": "NONE", "effects": "NONE"})
        self.assertEqual(rc, 0 if status == "HANDOFF_CONTEXT_ONLY" else 2)

    def test_valid_handoff_not_authorization(self):
        self.expect(fixture(), "HANDOFF_CONTEXT_ONLY")

    def test_identity_and_source_changes_hold_despite_old_approval(self):
        for key, val, status in (
            ("work-id", "OTHER-1", "HOLD_IDENTITY"),
            ("owner-id", "other_owner", "HOLD_IDENTITY"),
            ("source-revision", "a" * 40, "HOLD_SOURCE_CHANGED"),
            ("input-evidence-sha256", "b" * 64, "HOLD_SOURCE_CHANGED"),
            ("ledger-sha256", "0" * 64, "HOLD_INVALID_LEDGER"),
        ):
            with self.subTest(key=key):
                self.expect(fixture(), status, **{key: val})

    def test_expires_and_not_yet_created(self):
        for instant, status in (
            ("2030-01-01T00:59:59Z", "HOLD_TIME"),
            ("2030-01-01T01:00:00Z", "HANDOFF_CONTEXT_ONLY"),
            ("2030-01-02T00:59:59Z", "HANDOFF_CONTEXT_ONLY"),
            ("2030-01-02T01:00:00Z", "HOLD_TIME"),
            ("2030-01-02T01:00:01Z", "HOLD_TIME"),
        ):
            self.expect(fixture(), status, **{"as-of": instant})

    def test_state_transitions(self):
        for state, next_step, blocker, status in (
            ("READY", "review", None, "HANDOFF_CONTEXT_ONLY"),
            ("IN_PROGRESS", "review", None, "HANDOFF_CONTEXT_ONLY"),
            ("BLOCKED", "review", "pending_owner", "HOLD_NOT_RESUMABLE"),
            ("COMPLETE", None, None, "HOLD_NOT_RESUMABLE"),
        ):
            v = fixture()
            v["checkpoints"][-1].update(state=state,next_step_code=next_step,blocker_code=blocker)
            self.expect(v, status)

    def test_bad_metadata_and_broken_chain(self):
        for field, value in (
            ("supersedes", "unknown"), ("checkpoint_id", "cp1"),
            ("created_at", "2030-01-01T00:00:00Z"),
            ("expires_at", "2030-01-01T01:00:00Z"),
            ("evidence_refs", ["id", "id"]), ("prior_approval_refs", "approval"),
            ("owner_id", "alice@example.com"), ("next_step_code", None),
            ("authorization", "APPROVED"), ("state", "SUPERSEDED"),
        ):
            with self.subTest(field=field):
                v = fixture()
                v["checkpoints"][-1][field] = value
                self.expect(v, "HOLD_INVALID_LEDGER")

    def test_duplicate_keys_and_wrong_record_order(self):
        raw = json.dumps(fixture()).encode()
        self.expect(raw.replace(b'"schema":', b'"schema":"duplicate","schema":', 1), "HOLD_INVALID_LEDGER")
        v = fixture()
        v["checkpoints"].reverse()
        self.expect(v, "HOLD_INVALID_LEDGER")

    def test_same_revision_only_when_latest_ledger_is_pinned(self):
        v = fixture()
        old_sha = sha256(json.dumps(v).encode()).hexdigest()
        row = deepcopy(v["checkpoints"][-1])
        row.update(checkpoint_id="cp3", supersedes="cp2", created_at="2030-01-01T02:00:00Z")
        v["checkpoints"].append(row)
        self.expect(v, "HOLD_INVALID_LEDGER", **{"ledger-sha256": old_sha})
        self.expect(v, "HANDOFF_CONTEXT_ONLY", **{"as-of": "2030-01-01T02:00:00Z"})


if __name__ == "__main__":
    unittest.main()
