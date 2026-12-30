---
name: operational-data-workflow
description: Design or review cross-system operational imports, reconciliation, event handoffs, independent outcome verification, and evidence-bound learning. Use for selecting or benchmarking data, workflow, lineage, and evaluation tooling; not for authorizing an external action or training run.
---

# Operational data workflow

Date reflected: 28 December 2026.

Use the [operational data workflow practice](../../practices/operational-data-workflow.md) when the task needs a reliable transition from a source record to an externally observed outcome. Preserve the existing product's domain definitions, permissions, approval gates and authoritative ledger. Do not replace working code with a new framework merely to match a reference.

## Produce a decision, not a shopping list

1. Identify the actual owner, expected outcome, authoritative operating source and independent readback source, grain, cutoff, scope and permission. Unknown source or permissions means HOLD.
2. Map the existing importer, scheduler, evidence record and evaluator. Find the smallest unfilled capability; first compare the native baseline. Read only the matching stages in the practice.
3. Freeze fictional case families, version pairs, expected dispositions, limits and pass criteria before any trial. Complete the [adoption receipt](../../templates/operational-data-adoption.md). A referenced package is not an approved dependency; see [dependencies](../../practices/dependencies.md).
4. If a package trial is actually authorized, isolate it from other work, use exact versions and approved fixtures, verify the actual entry point and compare native and candidate on the same frozen population. No provider calls, customer data or external effects merely because this skill is loaded.
5. Separate proposals, accepted source receipts and independent outcomes. Late/conflicting/missing observations remain HOLD, not zero or success. Record all eligible cases, including unattempted or reopened.
6. State the result as reference-only, trial, adopt candidate or hold with exact evidence and remaining boundaries. The [shared evidence contract](../../practices/evidence-contract.md) and [contract testing](../../practices/contract-testing.md) remain the release gates; [frozen evaluation evidence](../../practices/testing.md#frozen-evaluation-evidence) governs any model comparison.

7. For simulation, optimization or policy comparisons, read [simulation, optimization and policy evidence](../../practices/operational-data-workflow.md#5-simulation-optimization-and-policy-evidence). Freeze rights, inputs and holdouts; independently validate feasibility and metrics; separate uncertainty, observed contribution and cash; retain the accepted condition with a fresh readback/reopen rule.
