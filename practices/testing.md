# Testing

The bar a change must clear before it is handed back, and which tests each kind of change needs.

Status: approved by the owner on 24 December 2026. Date reflected: 1 December 2026. Property tests for fixed bugs and test data in production added 11 December 2026. On 21 December 2026: a property test for every fixed bug, checks that prove every test file ran, the new-user check, and the access check after migrations. Rule 3, the merge bar, changed to checks passing locally on 24 December 2026.

## Every change

1. **Type check and the full test suite run locally,** and the result is quoted with counts and skips.
2. **Never skip, disable, weaken, quarantine, or delete a test to get green.** Say which test fails and why.
3. **Before merge, the checks pass locally on the head commit** (type check, full test suite, and every guard script the repo has), and the result is quoted with the commit SHA, counts, and skips, because a pass on an earlier head says nothing about the code being merged. A hosted CI result is quoted too when one ran on that commit, but the local run is the bar.

## By kind of change

| Change | Required test |
|---|---|
| Bug fix | The identical test fails on the exact original revision/build and passes on the exact fixed revision/build, with the same recorded conditions except the intended fix ([bug lifecycle](bug-lifecycle.md#prove)). The PR names the test and both identities; missing or noncomparable proof is HOLD. |
| Every bug fix | Also a property test over generated inputs (Hypothesis for Python, fast-check for TypeScript) that states the invariant the bug broke, with the failing input pinned as an explicit example (`@example` in Hypothesis, the `examples` option in fast-check) so it runs every time, because the repro covers one input and the property covers its neighbours. Do not rely on a saved failure database to keep the case, since Hypothesis can drop it on an upgrade. When a bug has no input to generate (a wrong word in copy), the PR says so and names the check that guards it instead. |
| New behaviour | Unit tests for the logic, and one test at the boundary the user or caller touches (route, function, screen) |
| Auth, permissions, RLS | A test per role: the allowed caller succeeds, another user and an anonymous caller are refused |
| Money, credits, limits | A concurrency test: N parallel requests against a balance of one, exactly one succeeds |
| Webhooks | An unsigned request is refused with no state change; a replayed signed event is a no-op |
| Migrations | Forward (and down, where it exists) on a throwaway copy; the read-back query; the [access check](deploy-and-rollback.md#database-migrations) after every run, including one that stopped partway |
| New error path | The error says what failed in words already approved, and a redaction test shows no secret in it |
| Screen | A simulator walk (Tier 1) or device walk (Tier 2), recorded per row; anything a simulator cannot exercise is listed as cannot be simmed |
| Served web template / stylesheet | Reproduce at the actual HTTP entry point with effective CSP/MIME/asset URLs; fail-first blocked CSS and fallback layout, then verify actual loaded styles/fonts, computed properties and established-template desktop/mobile comparison using [served web-template integrity](https://github.com/tatesocha/design-skills/blob/f8cf868e886ef22d3a206f230c14c1b125a01cd8/skills/design/artifact-preflight/references/served-web-template.md). Preserve unrelated security directives. A CSS 200, local build or unavailable browser/deployment does not establish served or production proof; record the boundary in the existing verification receipt. |
| Existing redesign | Use the pinned [redesign acceptance register](https://github.com/tatesocha/design-skills/blob/66b7fd75f31719742e639618bd81e1d083645545/skills/design/artifact-preflight/references/redesign-acceptance.md) for actual before/after evidence and owner-approved material drops; scoped behavior-preserving fixes retain the normal test bar. |

## End-to-end

- Web: Playwright against a preview deploy for the flows that make money or sign people in.
- iOS: Maestro flows on EAS for sign-in and the core flow, run before each cut.
- An end-to-end suite that is still a pilot is reported as a pilot, not as coverage.

## Checks that test the checks

- A guard script or CI check has a test that shows it still catches what it is for (feed it the bad case, assert it fails).
- **Every test file runs.** CI lists the test files in the repo, compares them with the files the runner reported results for, and fails on any file that did not run or ran only in part, because a runner pointed at the wrong folder, a glob that misses a new directory, or a step that stops early still reports green.
- **A broken test fails.** CI runs one canary test that is meant to fail, in its own step, and the job fails if that step passes, because a runner or wrapper that swallows failures turns every red result into green.
- Where logic is critical (approvals, money, signatures), mutation testing: every mutant must be killed by an assertion, not by a crash.
- Flaky tests are fixed or deleted with the owner's yes, never retried until green. A concurrency test runs several times in CI.

## Executable models for stateful workflows (optional)

When correctness depends on event ordering, evidence versions, concurrent observations, or a decision surviving repeated changes, first model a small, explicitly bounded piece of the workflow. This is an additional engineering tool, not a new release gate or a substitute for existing tests. [Quint](https://github.com/quint-co/quint), [TLA+ and TLC](https://lamport.azurewebsites.net/tla/tools.html) are reference approaches; choose tooling against the project's actual failure modes and reviewed dependency policy.

- Freeze the intended state machine, scope, input equivalence classes, initial states, transitions and invariants before testing. Keep the existing implemented contract and any stronger proposed contract separate; an abstract counterexample may expose an intentional behavior or a missing specification, not necessarily a confirmed bug.
- Check the complete reachable graph within its declared finite scope where feasible. Record the tool/version, limits, distinct reachable states, transitions, completion, and untested dimensions. Simulation and a bounded model check are not unbounded proof, and neither proves the implementation. Run faulted controls that really violate the invariants, not merely fail to start.
- Translate concrete model traces into fail-first tests through the application's actual entry point. Independently check the abstraction and outcome oracle. Distinguish shortest witnesses for each abstract state from executing every abstract edge against the implementation. Preserve the actual rate, authorization, and data-handling controls; use independent fictional test instances rather than production systems.
- Expand the model one meaningful boundary at a time: stale and recurring inputs, revision-bound decisions, idempotent retries, undo/recheck, multiple dependent checks, atomic persistence and concurrent changes, compatible migration/restart, and separately verified external outcomes. Run the same counterexamples against the candidate. If behavior materially changes, retain the old regression and obtain the appropriate decision on the intended contract rather than silently changing the expectation.
- Record what was actually observed, negative results, measured runtime/resource cost and remaining model-to-code or provider boundaries. Do not promote a candidate from abstract proof alone. Only keep an additional technique if it catches consequential gaps or improves a measured outcome without weakening the existing evidence contract.

## Frozen evaluation evidence

A green test runner does not establish that an evaluator saw the intended cases. Before a comparison or release gate, freeze a [case manifest](../templates/evaluation-manifest.json): named case IDs and input digests, explicit train/holdout membership, independent expected labels, grader author and exact grader version. Record the manifest's SHA-256 outside the evaluation run before grading; never regenerate it from the observed results. The holdout stays unseen during tuning; each input digest is unique across the entire manifest, including within a split. This schema has no independently frozen trial identity; duplicate inputs under different IDs would inflate the denominator or allow contradictory labels. A label author must differ from the grader author; a recorded identity is a declaration, not independent authentication.

Read the actual result through [the validator](../scripts/validate_evaluation.py), passing the previously recorded manifest SHA-256. Result JSON uses the manifest schema version, evaluation ID, grader and manifest digest; case rows carry ID, input digest, status (`graded`, `held`, `error`, `skipped`) and actual label (null when ungraded). Replay rows carry ID, minimized input digest and status; mutation rows carry ID and outcome. See the [synthetic receipt fixture](../tests/test_validate_evaluation.py) for the exact field names. It reports exact train and holdout denominators, correct, incorrect, held, errors and skipped; no missing/extra/duplicate case ID, wrong input digest or grader version can be treated as complete. Legitimate expected business dispositions (including a decision to hold) are labels; an ungraded case is different. Structural or incomplete evidence returns HOLD and a nonzero exit; wrong labels also return HOLD. A complete receipt only validates declared evidence, not execution, the correctness of labels or readiness to release.

For a generated counterexample, keep the minimized input digest and stable replay reference with the frozen case ID; a replay receipt must return the exact pinned input and pass. Retain the original fail-first pinned example in the product's tests. For a mutation run, freeze the expected mutant IDs and report outcomes separately: killed by assertion, survived, crash, timeout, invalid, or not run. Only assertion kills satisfy the critical-logic mutation bar above. Empty mutation or replay lists mean explicitly not run/not applicable, never proof of coverage. The validator does not execute the grader, test commands or mutants.

```bash
python3 -I scripts/validate_evaluation.py manifest.json results.json --expected-manifest-sha256 "$FROZEN_MANIFEST_SHA256"
```

### Calibrate a proxy against the intended outcome

A judge score, human preference, and an independently verified outcome answer different questions. Before using a model judge for triage or comparison, freeze the rubric, eligible cases, policy/model and grader versions, label sources, disagreement procedure, target population, calibration/untouched holdout and decision thresholds. Prefer deterministic outcome evidence wherever the criterion is observable. For a subjective criterion, have independent reviewers label results blind to the candidate and judge; reconcile disagreements or leave them unresolved. A deterministic critical contract failure is a failure regardless of any subjective quality score.

Tune the proxy on calibration cases only; audit it on the holdout against the independent labels or oracle. Report the confusion matrix (for binary dispositions), false-accept and false-reject rates with their respective actual-negative and actual-positive denominators, missing/abstained labels, coverage and appropriate uncertainty; inspect important predeclared slices and paired policy differences. A score is not calibrated confidence merely because the model reports it. Recheck calibration when the candidate, grader, population or context changes. If a ranking depends on a fragile threshold, the audit lacks coverage, the calibrated relationship does not transfer, or required oracle evidence is unavailable, the comparison stays HOLD. The proxy may support limited review triage; it cannot supply a contract receipt, owner's approval or release authority.

Synthetic check: of 20 independently labeled outcomes, a judge accepts 8 valid and 2 invalid, rejects 9 invalid and 1 valid. Accuracy is 17/20; false accept is 2/11, false reject 1/9, coverage 20/20. If one false accept is critical, the proposed decision gate fails despite 85% accuracy. If another eligible outcome has no label, disclose 20/21 coverage; do not silently shrink the sample. Adapted as a practice from [Causal Judge Evaluation](https://arxiv.org/abs/2512.11150), not an implementation of its estimator or its published experimental results.

### Repeated-trial reliability

For a nondeterministic task comparison, predeclare tasks, k trials per task, eligibility, reset/environment state, input and criterion, separate trial identity, model/grader revisions and retry policy before collecting results. Each task uses the same starting condition and acceptance criterion across its trials; preserve equivalent conditions across arms. Keep a task × trial receipt with all planned rows, including failed, held, missing or not-run rows. The existing unique-input manifest above deliberately does **not** express repeated-trial identity; do not duplicate cases in it, revise it after observing runs or treat a green retry as a pass. Keep this separate receipt in the existing authorized evidence record.

Report pooled per-trial verified success (successes over planned trials), complete-trial coverage, and empirical all-k reliability (tasks with all k independent outcome checks passed over all planned tasks). “At least one success” is a different measure. A missing or unverified required trial prevents claiming a complete comparison; known passes over planned rows can be labeled a conservative observed lower bound. Report tasks and trials, not just a percentage; choose an uncertainty method respecting tasks as the sampling unit and any shared conditions or dependencies. Do not assume independent trials or compute all-k as a pooled rate raised to k.

Synthetic check: three tasks with three trials each return P/P/P, P/P/F and P/F/F. Pooled success is 6/9, observed all-3 is 1/3, and at-least-one is 3/3, where P is independently verified pass and F is fail. Change one P to missing: coverage is 8/9; the completeness gate is HOLD, not an improved score. Inspired by the repeated-trial reliability metric in [τ-bench](https://arxiv.org/abs/2406.12045); this is the observed task-wise measure, not an assertion of trial independence or a reproduction of its benchmark.

### Blinded paired instruction comparisons (optional)

Use this companion to the frozen evaluation contract when deciding whether a changed skill, instruction set or prompt deserves its context and review cost. Do not add new general-purpose skills or remove a safety/approval rule because a comparison improves speed. For each important instruction first distinguish durable human judgment from a mechanically enforceable invariant; preserve the necessary guard and equivalence evidence before removing prose. A predeclared comparison isolates the exact instruction-only treatment A (baseline) and B (candidate) and freezes common mechanics/types/tests, model, rubric, environment/reset and held-out task inputs. A separate independent reader records code-and-test parity for the exact revisions; a digest alone cannot establish that parity.

Use paired blocks ABBA and BAAB with equal counts per task, in a frozen order, to observe each arm twice and mitigate simple order/drift effects. This does not guarantee randomization or remove correlated workload, caching, learning and interference; choose controls appropriate to the experiment. Record actual collection order, all planned trials including unobserved/failed/held attempts, independent reset receipts, treatment and observed artifact digests, full attributable cost and end-to-end time using the same boundaries. No best-of-retries, substitutions, untracked exclusions or early stopping. The evaluator remains outside the builder, collector and treatment-aware parity-review roles; send only opaque artifact identifiers and masked artifacts to reviewers, withholding the private assignment map. The receipt rejects blind identifiers equal to known treatment, frozen input, artifact, common-condition, role or evidence identifiers; distinct labels cannot demonstrate that actual masking occurred. Record a separate leakage audit; artifact-derived clues can still break blindness. A structurally valid receipt cannot authenticate actual masking, independence, source identity, task coverage, measurements or quality.

The opt-in mode of the existing stdlib evaluator checks the [fictional paired plan](../templates/paired-evaluation-manifest.json) and [fictional paired receipt](../templates/paired-evaluation-receipt.json). Supply the separately pinned SHA-256 of the exact frozen plan, as with ordinary evidence. The plan freezes minimum candidate acceptance and allowable degradation as integer parts per million; choose thresholds before collecting results. Missing observations or grades remain in the planned arm denominators, a missing/held parity or leakage review or any critical failure yields HOLD, and a zero accepted baseline is not a decision-quality comparison. All grades identify the masked artifact only; an assignment receipt is a separate restricted record, not sent to the grader. Identical bytes for the same task can legitimately appear in independent repeats. If their supplied grades contradict under the frozen rubric, hold the comparison and withhold the affected group from accepted counts until re-adjudication; keep every planned trial in the denominator. The same bytes on different tasks may legitimately be graded differently.

For complete eligible receipts report accepted/planned for both arms, recorded costs divided by verified accepted trials, and median across cases of each case's within-block B-minus-A timing median. This is descriptive paired arithmetic; no pooled repeated-run independence, percentile claim, statistical effect estimate, or automatic winner. The underlying outcome gate and actual independent evidence are still necessary; workflow cost and p95 and repeated all-k requirements remain in [agent harness](agent-harness.md#compare-quality-cost-and-time-at-the-outcome-boundary) and the earlier testing sections. The original manifest/evaluator mode is unchanged.

    python3 -I scripts/validate_evaluation.py paired-manifest.json paired-receipt.json --expected-manifest-sha256 <frozen-hash> --paired-comparison

For the fictional fixture, both arms accept 4/4, candidate elapsed time is 20 ms lower per block, and recorded cost per accepted trial is 2 cents each. Nothing here runs trials or predicts that an actual skill improves quality. COMPLETE means declared comparison consistency only, not verified blind review or release authority. Preserve the baseline (or HOLD) when an empirical comparison remains incomplete.

## New-user check before each release

Reviews, captures, and walks usually run on a demo account full of data, which hides the screens a new user sees first. Before each release or store build, walk the product as a brand-new account and record a pass or fail per row:

| Row | What to check |
|---|---|
| First run | Sign-up to the first useful screen, with no data imported |
| Empty | Every list, feed, and home screen with nothing in it: it says what to do next, never a blank screen or a spinner that never ends |
| Loading | A slow network (throttled in the browser or the simulator's network conditioner): placeholders, no layout jump, no double submit |
| Failure | Offline, a server error, a refused permission (camera, photos, notifications): a message in approved words and a way to retry |
| Large text | The largest accessibility text size on iOS and Android, and 200% zoom on the web: nothing cut off or overlapping, every button reachable |

A failed row is a bug like any other, with its repro and its property test. Rows a simulator cannot show go on the cannot be simmed list with an owner.

## Test data in production

Tests and walks that write to production (a test signup, a sandbox purchase, a seeded account) mark their rows at write time: a `test` flag or tag set by the test, not inferred later from an email pattern. Every count, dashboard, and "last real signup" figure excludes marked rows. Unmarked test rows make a quiet week look busy, and the owner plans from that number.

## Coverage

No coverage percentage target. Coverage is reviewed by risk: every path on the bug hunt's ranked list (other users' data, money, production writes, code execution) has a test.

For cross-system operational imports, handoff, provenance and bounded tool comparisons, use the [operational data workflow practice](operational-data-workflow.md) alongside this existing gate. Date reflected: 28 December 2026.
