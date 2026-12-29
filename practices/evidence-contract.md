# Shared evidence contract

Date reflected: 27 December 2026. These are optional portable records and offline consistency checks, not new services or permission changes. The repository's existing [risk-tiered merge policy](merging-and-production.md), [bug lifecycle](bug-lifecycle.md) and [testing](testing.md) remain the governing gates; actual approval follows the owner or applicable standing authorization.

## One sequence, separate meanings

| Stage | Record | What it establishes |
|---|---|---|
| Scope | [Component catalog](component-catalog.md) and current decision record | Named component, accountable owner, acceptance criteria, required verification boundaries and current source/build/runtime identity. |
| Freeze | [CI parity plan](ci-parity.md), [evaluation manifest](testing.md#frozen-evaluation-evidence) or [operational plan](operational-evidence.md) | Independently pinned expected inventory, threshold and identity before observed results. |
| Execute | [Verification receipt](../templates/verification-receipt.json), [version-pair receipt](../templates/version-pair-evidence.md) and applicable specialized records | Exact evidence of which checks were reported, where and against which revision. Raw evidence and actual runner/readback still need review. |
| Review | Independent reviewer checks actual logs, retained artifacts and source | Claim-specific disposition; missing boundaries HOLD rather than green. |
| Transfer | [Checkpoint ledger](agent-harness.md#cross-tool-checkpoint-contract) | Context and the next owner gate, never permission to repeat work or external effects. |

Use the same full source revision across records for claims about that candidate. Distinct baseline, old consumer/provider and actual deployed/runtime identities may legitimately differ; preserve their observed values instead of replacing them with the intended candidate. Bind an immutable artifact digest if there is a build. For every external evidence reference, keep the actual authorized receipt in the project system, not in this public repository. Record why a boundary is unverified, who owns it, and what would establish it.

Exit 0 has different meanings: the catalog's normal mode can include HOLD rows; its scope/age-constrained mode checks the declared inventory, not external readiness. A checkpoint context-only result grants no authority. Read each tool's actual status and uncovered boundaries, not just its exit code. A specialized checker cannot substitute for an actual test, runtime observation or independent reviewer. No checker creates authority. A passing *consistency* result is not an application result, provider observation, device verification, hosted CI pass or authorization to merge/deploy. Treat indeterminate, skipped, inaccessible or stale required evidence as HOLD. Any changed plan, version or relevant approved input needs a new review; do not silently lower denominators, change thresholds or replay approvals.

## Small pilot with current tooling

Start with one existing, authorized local-only test workflow. Keep the existing issue and PR. Pin the actual entry point, exact planned test IDs, runtime and lockfile identity before execution; capture fail-first and passing results and the actual negative control. Validate the receipt, then have a different reviewer compare the actual test logs and source against it. Record the same exact source revision in any optional eval/compatibility/operational/catalog artifact; do not synthesize evidence for unavailable boundaries. Add an opaque evidence reference in the checkpoint. The record points to evidence rather than duplicating it across tools. Do not migrate a project or introduce a new package just for these examples.

When reading in a different agent/tool, start with the authoritative tracker and current revision. Check the latest checkpoint against independently obtained current identity; use it only to understand the next bounded step. If necessary proof or approval is absent, keep the original work item active and report the gap rather than inventing continuity.

For cross-system operational imports, handoff, provenance and bounded tool comparisons, use the [operational data workflow practice](operational-data-workflow.md) alongside this existing gate. Date reflected: 28 December 2026.
