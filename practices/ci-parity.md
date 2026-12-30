# CI parity and verification receipts

An exit code is not a release receipt. Record the exact revision, the expected work, what really ran and where it ran. A local run and a hosted run are different evidence, even when they invoke the same tests.

Status: proposed practice; 27 December 2026. This extends the [testing](testing.md) and [deploy and rollback](deploy-and-rollback.md) rules; it does not change the owner-approved merge bar, add a hosted requirement to ordinary changes, or grant production authority.

## One frozen plan, one receipt

1. Before running tests, identify the full immutable revision, artifact SHA-256 if relevant, required checks, exact test/step IDs (from independent discovery, not the runner's reported successes), proof boundary, exact runtime/platform/lock/invocation metadata, evidence age limit, and negative-control ID and expected exit per check. Include optional boundaries that matter to the claim. The [template](../templates/verification-receipt.json) is unfilled and must HOLD; replace its placeholder IDs and revision. A deployment readback requires a planned artifact digest. Use a separate receipt for a separate artifact, revision or plan.
2. Have the reviewer or owner pin the canonical plan digest independently, **before execution**. Store it separately from the final receipt. Do not calculate the expected digest from the completed receipt; that would let omitted tests become a new denominator. The approved plan's inventory must be compared to actual discovery. A changed requirement needs a newly reviewed plan, never a smaller denominator silently.
3. Run the actual entry point. Record each planned check and exact item ID, outcome, full revision/artifact identity, runner or session ID, actual runtime/platform/interpreter or tool version, dependency lock and invocation digests, UTC observed timestamp, and the SHA-256 of the retained evidence file. Use a separate evidence file for the negative control where appropriate; a nonzero exit is necessary but an unrelated crash is not proof that the expected assertion caught the bad case. Never record a skipped, missing or partial run as passed.
4. Preserve the full raw evidence privately, with redaction where needed; no credentials, customer data or prompts in a receipt. Have a separate reviewer compare the raw evidence bytes and execution environment with the receipt, rather than trusting the pasted counts. If required, record a separate reviewer ID, decision, date and evidence digest; the subject digest binds the exact receipt without `review`. The validator compares declared IDs after Unicode NFC normalization and case folding, so a case-only or canonically equivalent spelling cannot establish separation. Different IDs alone do not authenticate people or prove independence.
5. Validate with the independently pinned plan. Attach the receipt and unresolved rows to the existing tracked item; preserve the [bug proof](bug-lifecycle.md) and real release records. Never turn a validator exit into approval to merge, deploy, spend, or call a provider.

## Boundary vocabulary

| Boundary | Meaning |
|---|---|
| `STATIC_REVIEW` | Source/design inspection only. |
| `LOCAL` | Test runner on an actual local runtime and clean pinned source. |
| `LOCAL_WORKFLOW` | Local workflow interpretation/emulation, not a hosted job. |
| `HOSTED_CI` | Observed actual hosted job on the named revision, with job and runner identity. |
| `BROWSER_MODEL` | DOM recorder, renderer logic, static geometry or mocked browser, not a real browser. |
| `ACTUAL_BROWSER` | Real browser process; name version, viewport and target revision in evidence. |
| `NATIVE_SIMULATOR` | Real simulator/emulator run, not a physical device. |
| `PHYSICAL_DEVICE` | Actual physical device and installed build. |
| `SYNTHETIC_PROVIDER` | Fake or recorded provider contract only. |
| `LIVE_PROVIDER` | Authorized actual provider observation, exact endpoint/version and scope. |
| `DEPLOYED_READBACK` | Post-deployment observation from the actual target; bind deployed artifact identity. |

These rows do not substitute for one another. A browser run in a simulated device viewport is an actual browser, not a physical phone. A mocked provider is not a live account. A hosted job that never started is `NOT_RUN`, not a failed application test. A known missing executable or unavailable credentials is not a pass. Approval for local verification never implies approval for a live effect.

## Make the local workflow comparable

- Pin runner OS/architecture, interpreter and actual executable version, dependencies/lock digest, browser/device version, workflow/action revision and relevant build configuration. Use a clean detached worktree; separate source hashes from build hashes. Do not substitute a dependency version silently.
- Compare exact expected workflow job/step/matrix IDs with observed completion IDs. Count every required step, even when the runner exits zero. Record skips and an absent job explicitly. Local tools such as [act](https://github.com/nektos/act) may help run parts of Actions, but [its documented limitations](https://nektosact.com/not_supported.html) include job timeouts, concurrency and permission semantics. Never mark it as hosted CI.
- Run a fail-first canary or pinned negative control that proves the runner detects the expected failure. Capture both the expected exit and actual exit alongside evidence of the failing assertion; a timeout or missing executable is not the intended canary failure. Check that reported test file and case IDs match the discovered inventory.
- First classify hosted startup errors separately from executing test failures. Quote actual runner/job evidence before offering alternate local proof. Follow the existing spending policy; never increase a budget, rerun paid jobs or bypass a required hosted gate to make an item green.
- A local exact-head pass may satisfy the current local merge bar where repo rules allow it, but it still requires independent exact-candidate review and explicit merge authorization. A new organization defaults to a separately authorized merger. Any required real provider, device, browser, deployment or hosted row remains held until actual evidence exists. A source merge is not proof of a shipped feature.

## Planned and observed runner identity

Each planned check contains a `runtime` object. A row that has execution evidence must report the same fields, obtained from the actual runtime, not copied from the plan:

- `interpreter` and `interpreter_version`: exact interpreter or runner/tool identity and observed version (a native runner names its native tool rather than fabricating an interpreter).
- `os`, `os_version`, `architecture`: actual platform name, version or image identity, and CPU architecture.
- `dependency_lock_sha256`: SHA-256 over the exact lockfile bytes. When several lockfiles matter, use a documented canonical inventory and digest of their path/digest pairs. A truly inapplicable lock is `null` with an explicit `lock_not_applicable_reason`; a present digest requires that reason to be `null`. Missing or inaccessible locks are not "not applicable".
- `invocation_sha256`: SHA-256 of the agreed canonical sanitized invocation descriptor: command/arguments or workflow/job/step IDs, relevant nonsecret configuration and working directory relative to the checked-out source. Keep the readable descriptor in the review evidence, not secrets or raw tokens; never hash credential values as a substitute for redaction. Hash the observed sanitized descriptor separately with the same method. The validator never executes the command.

The planned object is part of the independently pinned plan digest. Any missing or mismatched field in a purported execution is `HOLD` (including an optional row that actually claims execution). A genuinely `NOT_RUN` row retains `runtime: null` and states why. Expected values in a plan remain pinned even if a hosted runner was unavailable. Updating a planned version or invocation is a new reviewed plan, not retrospective parity. These are declared identities; the reviewer still verifies the actual executable version, platform, lock bytes and invocation rather than relying on self-reported metadata.

## Offline validator

The [validator](../scripts/check_verification_receipt.py) uses the Python standard library, reads one JSON file, performs no network calls and writes no files. Canonical hashes are SHA-256 of `json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=True, allow_nan=False).encode('utf-8')`. Array order is part of the digest; reviewer approval must bind the final ordered receipt.

```bash
# Before execution: inspect the plan and independently save this digest.
python3 -I scripts/check_verification_receipt.py plan-digest receipt.json
# After execution: use the independently stored value, not one recomputed from the receipt.
python3 -I scripts/check_verification_receipt.py check receipt.json --expected-plan-sha256 APPROVED_PLAN_SHA256
```

For historical or synthetic fixture replay only, pass `--as-of YYYY-MM-DDTHH:MM:SSZ`; the output marks caller-supplied replay time. Live gating must use the system clock. The reviewer hashes the object containing `schema`, `plan`, `author` and `results` to fill `review.subject_sha256`; `review.evidence_sha256` refers to the actual independent review record. A negative-control result contains `id`, `expected_exit`, `observed_exit`, and `evidence_sha256`; its ID and expected nonzero exit (1–125) is fixed in the plan. Leave nonexistent control evidence `null`, never invent a digest.

The exact item inventory is fixed per check. Individual item states are `PASS`, `FAIL`, `HOLD`, `SKIPPED`, `NOT_RUN`, `UNKNOWN`. A missing item is counted `NOT_RUN`; a `NOT_RUN` row containing execution evidence, missing whole check, unexpected ID, duplicate ID, invalid shape, contradictory pass, stale/future observation, wrong revision/artifact/boundary or runtime/platform/lock/invocation, missing required proof, failed negative control, missing required review, or any actual failed test causes `HOLD` (exit 2). Optional, genuinely unrun checks remain visible under `unverified` and do not authorize the claim they cannot establish. Every required check must pass. Exit 0 means `REQUIRED_EVIDENCE_RECORDED`, **not** that the validator verified artifact bytes, performed the tests, authenticated reviewer identity, contacted a provider or authorized release. It always reports `release_authorized: false`.

A trusted execution system must still check the actual logs, expected discovery inventory, artifact bytes and revision readback. The receipt is not a signature or attestation, and a digest of a claimed record does not prove its truth. This check is a conservative interchange format; no external integrations or dependencies are required.
