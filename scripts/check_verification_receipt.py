#!/usr/bin/env python3
"""Validate an offline verification receipt against an independently pinned plan.

Exit 0 means required evidence was recorded consistently, not that the claims or
artifact bytes have been independently authenticated. Exit 2 means HOLD.
"""
from __future__ import annotations

import argparse
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
import unicodedata

SCHEMA = 'verification-receipt/v1'
BOUNDARIES = {'LOCAL', 'LOCAL_WORKFLOW', 'HOSTED_CI', 'STATIC_REVIEW', 'BROWSER_MODEL', 'ACTUAL_BROWSER',
              'NATIVE_SIMULATOR', 'PHYSICAL_DEVICE', 'SYNTHETIC_PROVIDER', 'LIVE_PROVIDER', 'DEPLOYED_READBACK'}
OUTCOMES = {'PASS', 'FAIL', 'HOLD', 'SKIPPED', 'NOT_RUN', 'UNKNOWN'}
MAX_BYTES = 2_000_000


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'),
                                    ensure_ascii=True, allow_nan=False).encode('utf-8')).hexdigest()


def unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, 'duplicate JSON key')
        result[key] = value
    return result


def reject_constant(_):
    raise ValueError('nonfinite JSON value')


def read(path):
    with Path(path).open('rb') as f:
        raw = f.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, 'receipt too large')
    return json.loads(raw.decode('utf-8'), object_pairs_hook=unique_pairs, parse_constant=reject_constant)


def fields(value, keys, where):
    require(type(value) is dict and set(value) == set(keys.split()), where + ': unexpected/missing fields')


def text(value, where):
    require(type(value) is str and 0 < len(value) <= 512 and value == value.strip()
            and all(c.isprintable() for c in value),
            where + ': nonblank single-line text required')
    return value


def enum(value, options, where):
    require(type(value) is str and value in options, where + ': unknown enum')
    return value


def hash_text(value, where, lengths=(64,)):
    require(type(value) is str and len(value) in lengths and re.fullmatch(r'[0-9a-f]+', value) is not None,
            where + ': invalid digest')


def timestamp(value, where):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z', value) is not None,
            where + ': UTC timestamp required (YYYY-MM-DDTHH:MM:SSZ)')
    return datetime.strptime(value, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)


def indexed(rows, where):
    require(type(rows) is list and len(rows) <= 10_000, where + ': invalid list')
    out = {}
    for row in rows:
        require(type(row) is dict and 'id' in row, where + ': row ID required')
        key = text(row['id'], where + ' ID')
        require(key not in out, where + ': duplicate ID')
        out[key] = row
    return out


def runner_metadata(runtime, where):
    fields(runtime, 'interpreter interpreter_version os os_version architecture dependency_lock_sha256 lock_not_applicable_reason invocation_sha256', where)
    for key in ('interpreter', 'interpreter_version', 'os', 'os_version', 'architecture'):
        text(runtime[key], where + ' ' + key)
    if runtime['dependency_lock_sha256'] is None:
        text(runtime['lock_not_applicable_reason'], where + ' lock not applicable reason')
    else:
        hash_text(runtime['dependency_lock_sha256'], where + ' dependency lock digest')
        require(runtime['lock_not_applicable_reason'] is None, where + ': lock digest and exclusion reason conflict')
    hash_text(runtime['invocation_sha256'], where + ' sanitized invocation digest')


def plan_checks(plan):
    fields(plan, 'revision artifact_sha256 max_age_seconds independent_review_required checks', 'plan')
    hash_text(plan['revision'], 'revision', (40, 64))
    if plan['artifact_sha256'] is not None:
        hash_text(plan['artifact_sha256'], 'artifact digest')
    require(type(plan['max_age_seconds']) is int and 0 < plan['max_age_seconds'] <= 31_536_000, 'invalid evidence age limit')
    require(type(plan['independent_review_required']) is bool, 'review requirement must be boolean')
    checks = indexed(plan['checks'], 'planned checks')
    for check in checks.values():
        fields(check, 'id boundary required items negative_control_id negative_control_expected_exit runtime', 'planned check')
        enum(check['boundary'], BOUNDARIES, 'planned boundary')
        runner_metadata(check['runtime'], 'planned runtime')
        require(type(check['required']) is bool, 'required must be boolean')
        items = check['items']
        require(type(items) is list and 0 < len(items) <= 10_000, 'expected items must be nonempty list')
        require(len({text(v, 'expected item') for v in items}) == len(items), 'duplicate expected item')
        code = check['negative_control_expected_exit']
        require(code is None or (type(code) is int and 1 <= code <= 125), 'planned negative control must expect nonzero exit (1–125)')
        if code is None:
            require(check['negative_control_id'] is None, 'unplanned negative control ID')
        else:
            text(check['negative_control_id'], 'planned negative control ID')
        if check['boundary'] == 'DEPLOYED_READBACK':
            require(plan['artifact_sha256'] is not None, 'deployed readback requires artifact digest')
    require(any(c['required'] for c in checks.values()), 'plan has no required check')
    return checks


def check(receipt, expected_plan_sha256, as_of):
    fields(receipt, 'schema plan author results review', 'receipt')
    require(receipt['schema'] == SCHEMA, 'unknown schema')
    text(receipt['author'], 'author')
    plan = receipt['plan']
    planned = plan_checks(plan)
    hash_text(expected_plan_sha256, 'independently pinned plan digest')
    require(digest(plan) == expected_plan_sha256, 'plan differs from independently pinned digest')
    observed = indexed(receipt['results'], 'observed checks')
    require(set(observed) == set(planned), 'observed check inventory differs from plan (missing/extra)')
    counts = Counter({state: 0 for state in sorted(OUTCOMES)})
    problems, unverified, observation_times, summaries = [], [], [], []
    for key, row in observed.items():
        spec = planned[key]
        fields(row, 'id boundary revision artifact_sha256 outcome items execution_id runtime observed_at evidence_sha256 negative_control reason', 'check result')
        require(row['boundary'] == spec['boundary'], key + ': wrong boundary')
        require(row['revision'] == plan['revision'] and row['artifact_sha256'] == plan['artifact_sha256'], key + ': wrong revision/artifact')
        state = enum(row['outcome'], OUTCOMES, 'check outcome')
        items = indexed(row['items'], 'observed items')
        expected_items = set(spec['items'])
        require(set(items) <= expected_items, key + ': unexpected item')
        for item in items.values():
            fields(item, 'id outcome', 'item result')
            counts[enum(item['outcome'], OUTCOMES, 'item outcome')] += 1
        missing = expected_items - set(items)
        counts['NOT_RUN'] += len(missing)
        item_counts = Counter(i['outcome'] for i in items.values())
        item_counts['NOT_RUN'] += len(missing)
        summaries.append({'id': key, 'boundary': spec['boundary'], 'required': spec['required'], 'outcome': state,
                          'expected': len(expected_items), 'recorded': len(items), 'missing_ids': sorted(missing),
                          'item_counts': dict(item_counts)})
        if state == 'PASS':
            require(not missing and all(i['outcome'] == 'PASS' for i in items.values()), key + ': PASS without all items passing')
            require(row['reason'] is None, key + ': PASS must have no hold reason')
        else:
            text(row['reason'], key + ' reason')
            unverified.append({'id': key, 'boundary': spec['boundary'], 'outcome': state, 'required': spec['required']})
            if spec['required'] or state == 'FAIL' or any(i['outcome'] == 'FAIL' for i in items.values()):
                problems.append(key + ': required proof missing or failed')
        metadata = [row[k] for k in ('execution_id', 'runtime', 'observed_at', 'evidence_sha256')]
        has_run = any(v is not None for v in metadata)
        if state == 'NOT_RUN':
            require(not items and not has_run and row['negative_control'] is None, key + ': NOT_RUN has execution evidence')
        if state in ('PASS', 'FAIL') or items or row['negative_control'] is not None or has_run:
            text(row['execution_id'], key + ' execution ID')
            runner_metadata(row['runtime'], key + ' runtime')
            require(row['runtime'] == spec['runtime'], key + ': runtime, platform, invocation or lock differs from plan')
            hash_text(row['evidence_sha256'], key + ' evidence digest')
            at = timestamp(row['observed_at'], key + ' observed_at')
            require(0 <= (as_of-at).total_seconds() <= plan['max_age_seconds'], key + ': observation stale or future')
            observation_times.append(at)
        control = row['negative_control']
        expected_exit = spec['negative_control_expected_exit']
        if control is not None:
            fields(control, 'id expected_exit observed_exit evidence_sha256', 'negative control')
            require(control['id'] == spec['negative_control_id'], key + ': wrong negative control ID')
            require(type(control['expected_exit']) is int and type(control['observed_exit']) is int
                    and expected_exit is not None and control['expected_exit'] == expected_exit,
                    key + ': negative control plan mismatch')
            hash_text(control['evidence_sha256'], key + ' negative control evidence')
            if control['observed_exit'] != expected_exit:
                problems.append(key + ': negative control did not return expected failure')
        elif expected_exit is not None and state == 'PASS':
            problems.append(key + ': negative control missing')
    review = receipt['review']
    if review is None:
        if plan['independent_review_required']:
            problems.append('independent review missing')
    else:
        fields(review, 'reviewer decision reviewed_at subject_sha256 evidence_sha256 reason', 'review')
        reviewer = text(review['reviewer'], 'reviewer')
        # Conservative comparison of declared IDs, not authentication of distinct people.
        canonical = lambda value: unicodedata.normalize('NFC', value).casefold()
        require(canonical(reviewer) != canonical(receipt['author']), 'reviewer equals author (canonical ID)')
        decision = enum(review['decision'], {'ACCEPT', 'HOLD'}, 'review decision')
        at = timestamp(review['reviewed_at'], 'reviewed_at')
        require(0 <= (as_of-at).total_seconds() <= plan['max_age_seconds'] and all(at >= t for t in observation_times), 'review stale, future or predates observation')
        hash_text(review['evidence_sha256'], 'review evidence')
        subject = {k: receipt[k] for k in ('schema', 'plan', 'author', 'results')}
        require(review['subject_sha256'] == digest(subject), 'review does not bind exact receipt subject')
        if decision == 'HOLD':
            text(review['reason'], 'review reason')
            problems.append('independent reviewer held')
        else:
            require(review['reason'] is None, 'accepted review must have no hold reason')
    return {'status': 'HOLD' if problems else 'REQUIRED_EVIDENCE_RECORDED', 'plan_sha256': digest(plan),
            'receipt_sha256': digest(receipt), 'counts': dict(counts), 'unverified': sorted(unverified, key=lambda r: r['id']),
            'checks': sorted(summaries, key=lambda r: r['id']), 'problems': problems,
            'review_status': 'NOT_RECORDED' if review is None else review['decision'],
            'evaluated_at': as_of.strftime('%Y-%m-%dT%H:%M:%SZ'), 'release_authorized': False,
            'scope': 'Structural and declared policy consistency only; actual execution, identity and evidence bytes are not authenticated.'}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    print_plan = sub.add_parser('plan-digest', help='Validate and hash the plan before running; pin through independent review.')
    print_plan.add_argument('receipt')
    verify = sub.add_parser('check', help='Check receipt against previously approved plan digest.')
    verify.add_argument('receipt')
    verify.add_argument('--expected-plan-sha256', required=True)
    verify.add_argument('--as-of', help='Explicit UTC time for historical/synthetic replay only; defaults to current UTC.')
    args = parser.parse_args(argv)
    try:
        receipt = read(args.receipt)
        if args.command == 'plan-digest':
            fields(receipt, 'schema plan author results review', 'receipt')
            require(receipt['schema'] == SCHEMA, 'unknown schema')
            plan_checks(receipt['plan'])
            print(digest(receipt['plan']))
            return 0
        now = timestamp(args.as_of, 'as_of') if args.as_of is not None else datetime.now(timezone.utc)
        result = check(receipt, args.expected_plan_sha256, now)
        result['time_basis'] = 'CALLER_SUPPLIED_REPLAY_TIME' if args.as_of is not None else 'SYSTEM_CLOCK'
    except (ValueError, TypeError, KeyError, OSError, RecursionError) as exc:
        result = {'status': 'HOLD', 'problems': [str(exc)], 'release_authorized': False}
    print(json.dumps(result, sort_keys=True))
    return 2 if result['status'] == 'HOLD' else 0


if __name__ == '__main__':
    sys.exit(main())
