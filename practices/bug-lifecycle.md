# Bug lifecycle

How a bug moves from report to closed, and what proof closes it. Findings from a [bug hunt](../skills/bug-hunt/SKILL.md) enter at Intake like any other bug.

Date reflected: 12 November 2026. Property test per fix, root cause at fix, and bug families added 21 December 2026. Original/fixed build identities and comparable repro conditions clarified 30 December 2026.

## The stages

Intake, track, fix, validate, prove, close, then watch after the next cut.

| Stage | Done when |
|---|---|
| Intake | The bug is one tracked item with a symptom, a surface, and the build or commit where it was seen. |
| Track | The item has a type label, one owner, and a status that matches reality. |
| Fix | A failing repro exists on the build before the fix, and the fix is limited to what the repro needs. |
| Validate | The identical repro is run on the distinct fixed build under the original recorded conditions; both revisions and results are recorded. |
| Prove | The proof record has the original and fixing commits, before and after artifact identities where applicable, the comparable conditions and a walk outcome per row. |
| Close | The fix is merged and the proof record is attached. |
| Watch | Any recurrence after the next cut is logged against that cut. |

## Intake

1. Every bug becomes one tracked item before any work starts. Ideas and questions are not bugs.
2. The item carries the `type: bug` label, one owner label and an assignee (see [labels and triage](labels-and-triage.md)).
3. A bug found during a walk is logged against that walk and the cut it was found in.
4. A duplicate is linked to the original and closed as a duplicate. It is never fixed twice.

## Track

- Status is `in progress` while the fix is being made.
- An item closes only when its proof record is attached (see Close below). Merging a fix alone does not close the bug.
- Status is never ahead of the evidence. If the fix is merged but not validated, the item stays open and says so.

## Fix

- Before starting, write the standard in one line: the repro steps and the expected result.
- Show the repro failing on the current build. A fix with no failing repro is not a fix, it is a guess.
- Change only what the repro needs. Unrelated cleanup goes in its own item.
- Add a property test that states the invariant the bug broke, with the failing input pinned as an explicit example ([testing](testing.md#by-kind-of-change)), because the repro proves one input and the property covers the inputs next to it.
- Write the root cause on the item in one line: the assumption that was wrong, not the symptom. It is what groups the bug into a family.
- If two attempted corrections depend on the same assumption and fail the same acceptance gate, pause that approach. Write the shared assumption and a bounded observation that would distinguish it from a plausible alternative; run the check against pinned evidence or mark it held. Resume only with a supported premise; retain both failed attempts and do not loosen the gate.
- Never skip, disable, or quarantine a test to get green.

## Validate

- Run the identical repro on the original revision/build (fail) and fixed revision/build (pass). Pin both full source SHAs and, where applicable, built artifact IDs or digests. Record the same test input/fixture, repro steps or test version, runtime/device, configuration, dependency versions, and starting state. Keep conditions identical except the intended fix; document any unavoidable difference and independently establish comparability, or mark the proof HOLD.
- Report results in two lists, never mixed:
  - **Walked:** the repro was run and the result was seen. Pass or fail.
  - **Cannot be simmed:** the step needs a real device, a real account, a purchase, push, or the camera. Name the reason and the owner who can run it. Never report these as verified.
- Give the fix a walk tier, using the same tiers as the post-cut walk (see [walk tiers](../case-studies/01-release-cut-policy.md#quality-before-and-after-a-release)): Tier 1 for a visible or shared-flow fix, Tier 2 for anything only a device can show, Tier 3 for copy, backend, flag-off, or docs fixes.
- The walk runs after merge and never holds it. Its result feeds the proof record in the next stage, and a Tier 1 or Tier 2 fix stays open until that walk is recorded.

## Prove

The proof record for a bug holds:

- the PR link and the commit SHA that landed on main;
- the failing original revision/build and passing fixed revision/build, exact source SHAs and artifact identities where applicable, the identical recorded reproduction conditions (except the intended fix), and observed results;
- the name of the property test and the pinned failing input;
- the walk outcome for each row, including silence-is-not-a-result rows marked as not run;
- the cut the fix shipped in, once it is cut.

A proof record with a missing row is incomplete. Say which row is missing and why.

## Close

An item closes when all of these are true:

1. The fix is merged to main.
2. The after-proof is recorded, with the commit SHA.
3. Any part that needs a device is in the "cannot be simmed" list with an owner, not counted as passed.

If one of these is false, the item stays open and the reason is written on it.

## Watch

- A bug found after a cut is logged against that cut.
- The measure is bugs found after each cut, reported from the record, not estimated (see [case study 1](../case-studies/01-release-cut-policy.md)).

## Bug families

One fixed bug often has siblings with the same cause in other places. Fixing one site leaves the rest live, so bugs are grouped by root cause and the group is sized as work.

1. **Bugs that share a root cause are one family,** tracked as one item that links each bug in it. A bug whose cause matches no family starts a new one.
2. **Each family is searched for its other sites:** a code search for the pattern, and the family's property test run against every caller it fits. The number of likely sites is the family's fan-out.
3. **Each family gets a score: weight times fan-out.** Weight comes from the worst bug in the family on the bug hunt's ranking (other users' data, money, production writes, code execution, everything else). The score and an hours estimate go on the item, so the work can be planned like any other.
4. **A share of each cycle goes to the top families,** in score order. The owner sets the share. A family closes when every likely site is fixed or ruled out with a reason, each fix with its own property test.
5. **The bug backlog and the property-test backlog are kept current:** every bug logged, every planned property test listed with its family and score, so the size of the remaining work is a number, not a guess.

## First observed failure in evaluated traces

Before fixing a taxonomy for model-assisted workflows, inspect a defined sample of eligible traces, including passes and unavailable traces, against the frozen criterion. On an exploratory sample, record the earliest independently observed divergence, its evidence reference, downstream symptoms, and any separately confirmed independent failure. Assign an unknown/insufficient-evidence category where the trace has a missing or ambiguous stage; earliest observed is not necessarily causal. Confirm the causal assumption with the actual entry-point repro and invariant before calling it a root cause. Agree on a small category set from observed cases, freeze its version and examples, then have a second reviewer recode a held-out sample without seeing the first labels; record disagreements, adjudication and remaining ambiguity. Keep raw content in the authorized evidence system, with opaque references in this record.

Report eligible traces, reviewed traces, traces with at least one failure and first-failure counts, including unknown/unreviewed. Record separately proven independent failures and consequence counts rather than adding all symptoms to the root-cause denominator. Synthetic check: an omitted required input causes an incorrect draft, a failed check and rework. That's one suspected upstream failure with three recorded effects; a separately reproduced stale-clock defect may be a second failure, but the trace is still one affected trace. If the input stage was not observed, leave the cause unknown. Convert confirmed recurring defects to the existing fail-first tests and bug family process, not a second backlog. No trace proves authorization or permits wider data access. For the distinction between what a workflow did and the independently graded outcome, see [Demystifying evals for AI agents](https://www.anthropic.com/research/demystifying-evals-for-ai-agents).

## Closeouts

Every closeout reports counts by state: closed, open, built but not wired, partially built, killed (with who decided), and fell off (named, never silent).
