"""Offline actual CLI acceptance and meaningful variations; no project data."""
import copy
import hashlib
import itertools
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / 'scripts/check_verification_receipt.py'
NOW = '2026-01-02T12:00:00Z'
AT = '2026-01-02T11:00:00Z'
REVIEW_AT = '2026-01-02T11:10:00Z'
REV = 'a' * 40
ART = 'b' * 64
EVIDENCE = 'c' * 64


def digest(v):
    return hashlib.sha256(json.dumps(v, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode()).hexdigest()


def runtime():
    return {'interpreter': 'CPython', 'interpreter_version': '3.12.16', 'os': 'Linux', 'os_version': 'example-1',
            'architecture': 'x86_64', 'dependency_lock_sha256': 'e'*64, 'lock_not_applicable_reason': None,
            'invocation_sha256': 'f'*64}


def fixture():
    plan = {'revision': REV, 'artifact_sha256': ART, 'max_age_seconds': 7200,
            'independent_review_required': True, 'checks': [
                {'id': 'unit', 'boundary': 'LOCAL', 'required': True, 'items': ['test_a', 'test_b'], 'negative_control_id': 'intentional-failure', 'negative_control_expected_exit': 1},
                {'id': 'hosted', 'boundary': 'HOSTED_CI', 'required': False, 'items': ['job_a'], 'negative_control_id': None, 'negative_control_expected_exit': None},
                {'id': 'browser', 'boundary': 'ACTUAL_BROWSER', 'required': True, 'items': ['first_run'], 'negative_control_id': None, 'negative_control_expected_exit': None}]}
    for check in plan['checks']: check['runtime'] = runtime()
    def row(check, ran=True):
        return {'id': check['id'], 'boundary': check['boundary'], 'revision': REV, 'artifact_sha256': ART,
                'outcome': 'PASS' if ran else 'NOT_RUN', 'items': [{'id': i, 'outcome': 'PASS'} for i in check['items']] if ran else [],
                'execution_id': 'synthetic-run' if ran else None, 'runtime': copy.deepcopy(check['runtime']) if ran else None,
                'observed_at': AT if ran else None, 'evidence_sha256': EVIDENCE if ran else None,
                'negative_control': {'id': 'intentional-failure', 'expected_exit': 1, 'observed_exit': 1, 'evidence_sha256': EVIDENCE} if ran and check['negative_control_expected_exit'] is not None else None,
                'reason': None if ran else 'Hosted credits unavailable'}
    receipt = {'schema': 'verification-receipt/v1', 'plan': plan, 'author': 'author-1',
               'results': [row(c, c['id'] != 'hosted') for c in plan['checks']], 'review': None}
    seal(receipt)
    return receipt


def seal(receipt):
    receipt['review'] = {'reviewer': 'reviewer-2', 'decision': 'ACCEPT', 'reviewed_at': REVIEW_AT,
                         'subject_sha256': digest({k: receipt[k] for k in ('schema', 'plan', 'author', 'results')}),
                         'evidence_sha256': 'd' * 64, 'reason': None}


class ReceiptCLI(unittest.TestCase):
    def run_cli(self, receipt, *, expected=None, raw=None):
        expected = expected or digest(receipt['plan'])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'receipt.json')
            path.write_text(json.dumps(receipt) if raw is None else raw, encoding='utf-8')
            before = path.read_bytes()
            p = subprocess.run([sys.executable, '-I', str(SCRIPT), 'check', str(path), '--expected-plan-sha256', expected,
                                '--as-of', NOW], capture_output=True, text=True)
            self.assertEqual(path.read_bytes(), before)
            self.assertIn(p.returncode, (0, 2), p.stderr)
            return p.returncode, json.loads(p.stdout)

    def test_accepted_required_evidence_distinguishes_optional_boundary(self):
        rc, out = self.run_cli(fixture())
        self.assertEqual(rc, 0)
        self.assertEqual(out['status'], 'REQUIRED_EVIDENCE_RECORDED')
        self.assertFalse(out['release_authorized'])
        self.assertEqual(out['unverified'], [{'id': 'hosted', 'boundary': 'HOSTED_CI', 'outcome': 'NOT_RUN', 'required': False}])
        self.assertEqual(out['counts']['PASS'], 3)

    def test_plan_cannot_be_shrunk_or_revision_swapped_against_external_digest(self):
        for field in ('checks', 'revision', 'artifact_sha256'):
            r = fixture(); expected = digest(r['plan'])
            if field == 'checks':
                r['plan']['checks'].pop(); r['results'].pop()
            else:
                r['plan'][field] = 'e' * len(r['plan'][field])
                for item in r['results']: item[field] = r['plan'][field]
            seal(r)
            self.assertEqual(self.run_cli(r, expected=expected)[0], 2)

    def test_missing_or_duplicate_inventory_is_not_a_pass(self):
        for change in ('missing_check', 'duplicate_check', 'extra_check', 'missing_item', 'duplicate_item', 'extra_item'):
            r = fixture(); row = r['results'][0]
            if change == 'missing_check': r['results'].pop()
            elif change == 'duplicate_check': r['results'].append(copy.deepcopy(row))
            elif change == 'extra_check': r['results'].append(dict(row, id='unknown'))
            elif change == 'missing_item': row['items'].pop()
            elif change == 'duplicate_item': row['items'].append(copy.deepcopy(row['items'][0]))
            else: row['items'].append({'id': 'new_test', 'outcome': 'PASS'})
            seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, change)

    def test_outcome_and_boundary_are_not_interchangeable(self):
        for outcome in ('FAIL', 'HOLD', 'SKIPPED', 'NOT_RUN', 'UNKNOWN'):
            r = fixture(); row = r['results'][0]; row['items'][0]['outcome'] = outcome; row['outcome'] = outcome
            row['reason'] = 'Not fully executed'; seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, outcome)
        for boundary in ('LOCAL_WORKFLOW', 'HOSTED_CI', 'BROWSER_MODEL', 'NATIVE_SIMULATOR', 'PHYSICAL_DEVICE', 'SYNTHETIC_PROVIDER', 'LIVE_PROVIDER', 'DEPLOYED_READBACK'):
            r = fixture(); r['results'][2]['boundary'] = boundary; seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, boundary)

    def test_negative_control_must_actually_fail_as_planned(self):
        for bad in (None, {'id': 'intentional-failure', 'expected_exit': 1, 'observed_exit': 0, 'evidence_sha256': EVIDENCE},
                    {'id': 'intentional-failure', 'expected_exit': 0, 'observed_exit': 0, 'evidence_sha256': EVIDENCE},
                    {'id': 'intentional-failure', 'expected_exit': 2, 'observed_exit': 1, 'evidence_sha256': EVIDENCE},
                    {'id': 'intentional-failure', 'expected_exit': True, 'observed_exit': True, 'evidence_sha256': EVIDENCE}):
            r = fixture(); r['results'][0]['negative_control'] = bad; seal(r)
            self.assertEqual(self.run_cli(r)[0], 2)

    def test_stale_future_or_incomplete_identity(self):
        for field, value in itertools.chain((('observed_at', x) for x in ('2026-01-02T09:59:59Z', '2026-01-02T12:00:01Z', None)),
                                             (('revision', 'e'*40), ('artifact_sha256', 'e'*64), ('runtime', None), ('execution_id', None), ('evidence_sha256', None))):
            r = fixture(); r['results'][0][field] = value; seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, field)

    def test_review_binds_exact_results_not_same_author(self):
        for field, val in (('reviewer', 'author-1'), ('decision', 'HOLD'), ('reviewed_at', '2026-01-02T10:59:59Z'),
                           ('reviewed_at', '2026-01-02T12:00:01Z'), ('subject_sha256', 'e'*64), ('evidence_sha256', None)):
            r = fixture(); r['review'][field] = val
            self.assertEqual(self.run_cli(r)[0], 2, field)
        r = fixture(); r['results'][0]['runtime'] = 'other runtime'; self.assertEqual(self.run_cli(r)[0], 2)
        r = fixture(); r['review'] = None; self.assertEqual(self.run_cli(r)[0], 2)

    def test_no_required_checks_and_duplicate_json_hold(self):
        r = fixture()
        for c in r['plan']['checks']: c['required'] = False
        seal(r); self.assertEqual(self.run_cli(r)[0], 2)
        r = fixture(); raw = json.dumps(r).replace('"author": "author-1"', '"author": "other", "author": "author-1"')
        self.assertEqual(self.run_cli(r, raw=raw)[0], 2)

    def test_reordering_preserves_disposition_when_bound(self):
        for order in itertools.permutations(range(3)):
            r = fixture(); r['results'] = [r['results'][i] for i in order]; r['results'][order.index(0)]['items'].reverse(); seal(r)
            self.assertEqual(self.run_cli(r)[0], 0)

    def test_actual_failed_optional_check_does_not_go_green(self):
        r = fixture(); row = r['results'][1]; row.update(outcome='FAIL', reason='Observed failure', execution_id='job-fail', runtime=runtime(),
                     observed_at=AT, evidence_sha256=EVIDENCE, items=[{'id':'job_a','outcome':'FAIL'}]); seal(r)
        self.assertEqual(self.run_cli(r)[0], 2)

    def test_pin_control_identity_and_not_run_semantics(self):
        r = fixture(); r['results'][0]['negative_control']['id'] = 'unrelated-failed-command'; seal(r)
        self.assertEqual(self.run_cli(r)[0], 2)
        r = fixture(); row = r['results'][1]; row.update(items=[{'id':'job_a','outcome':'PASS'}], runtime=runtime(),
                  execution_id='not-run', observed_at=AT, evidence_sha256=EVIDENCE); seal(r)
        self.assertEqual(self.run_cli(r)[0], 2)
        r = fixture(); row = r['results'][1]; row.update(runtime=runtime(), execution_id='not-run', observed_at=AT,
                  evidence_sha256=EVIDENCE); seal(r)
        self.assertEqual(self.run_cli(r)[0], 2)

    def test_plan_digest_cli_and_missing_item_counts(self):
        r = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp, 'receipt.json'); path.write_text(json.dumps(r))
            p = subprocess.run([sys.executable, '-I', str(SCRIPT), 'plan-digest', str(path)], capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr); self.assertEqual(p.stdout.strip(), digest(r['plan']))
        r['results'][1]['outcome'] = 'UNKNOWN'; r['results'][1]['reason'] = 'No proof'; seal(r)
        rc, out = self.run_cli(r); self.assertEqual(rc, 0)
        self.assertEqual(out['time_basis'], 'CALLER_SUPPLIED_REPLAY_TIME')
        self.assertEqual(out['counts']['NOT_RUN'], 1)
        self.assertEqual(next(c for c in out['checks'] if c['id']=='hosted')['missing_ids'], ['job_a'])

    def test_runtime_invocation_lock_platform_are_independently_pinned(self):
        bad = {'interpreter':'PyPy', 'interpreter_version':'3.13.5', 'os':'Darwin', 'os_version':'example-2',
               'architecture':'aarch64', 'dependency_lock_sha256':'9'*64, 'invocation_sha256':'8'*64}
        for field, replacement in bad.items():
            r = fixture(); r['results'][0]['runtime'][field] = replacement; seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, field)
            r = fixture(); r['results'][0]['runtime'].pop(field); seal(r)
            self.assertEqual(self.run_cli(r)[0], 2, field)
            r = fixture(); original = digest(r['plan']); r['plan']['checks'][0]['runtime'][field] = replacement
            r['results'][0]['runtime'][field] = replacement; seal(r)
            self.assertEqual(self.run_cli(r, expected=original)[0], 2, field)

    def test_lock_not_applicable_requires_explicit_pinned_reason(self):
        r = fixture()
        for target in (r['plan']['checks'][0],r['results'][0]):
            target['runtime']['dependency_lock_sha256'] = None
            target['runtime']['lock_not_applicable_reason'] = 'stdlib-only Python script'
        seal(r); self.assertEqual(self.run_cli(r)[0], 0)
        for replacement in (None,'','  '):
            invalid = copy.deepcopy(r)
            for target in (invalid['plan']['checks'][0],invalid['results'][0]):target['runtime']['lock_not_applicable_reason']=replacement
            seal(invalid);self.assertEqual(self.run_cli(invalid)[0],2)
        r = fixture()
        for target in (r['plan']['checks'][0],r['results'][0]):target['runtime']['lock_not_applicable_reason']='contradictory'
        seal(r); self.assertEqual(self.run_cli(r)[0],2)
        r = fixture();r['results'][0]['runtime']['dependency_lock_sha256']=None;r['results'][0]['runtime']['lock_not_applicable_reason']='unused'
        seal(r);self.assertEqual(self.run_cli(r)[0],2)

    def test_reviewer_canonical_id_is_not_author_with_different_case(self):
        for author, reviewer in [('author-1', 'AUTHOR-1'), ('Straße', 'STRASSE'), ('Café', 'CAFE\u0301')]:
            with self.subTest(author=author, reviewer=reviewer):
                r = fixture(); r['author'] = author; seal(r); r['review']['reviewer'] = reviewer
                self.assertEqual(self.run_cli(r)[0], 2, (author, reviewer))
        r = fixture(); r['review']['reviewer'] = 'REVIEWER-2'
        self.assertEqual(self.run_cli(r)[0], 0)
