# Operational evidence

A passing test or a deployed build is not evidence that an operating signal was observed. Define the
acceptance standard before collecting results and keep it with the release record. This complements
[testing](testing.md), [deploy and rollback](deploy-and-rollback.md), and [incidents](incidents.md).

## Before a check

For each affected user-facing or operational path, declare the exact scope, candidate commit and target
environment, observation window, check owner, expected signals, units, denominator, minimum sample size,
quantitative pass threshold, maximum reporting delay and maximum evidence age. Define the threshold from
an approved service/acceptance requirement or a documented comparable baseline, not after seeing results.
Keep the baseline and candidate scope, unit, collection method, workload distribution and time window
comparable. Record exceptions separately. Before collection, have an independent plan owner/reviewer authorize and pin
the exact expected plan in the existing trusted release record, separate from the observed record. A percentage without its numerator and denominator, averages
that hide a consequential tail, or a sample below the declared minimum cannot pass.

Pick metrics that correspond to the outcome: request completion, correct accepted results, error/non-completion
rate, end-to-end latency (explicit percentile/unit and population), queue age, processing/freshness delay or
reconciliation count. A complete operation, a delivered artifact and an emitted status are separate facts.
For each required signal, declare what should be observed and when, including missing, stale, late or failed
observations. Define one negative/failure control for each required signal from a local synthetic fixture
or authorized isolated test: show that the check recognises an ordinary expected failure, not merely a green
happy path. Never inject failures, run load, generate production traffic, or change live systems for this
practice. Any independent live observation is separately authorized, passive, and obtained through the existing
release workflow.

## Record observations, not assertions

Use the [record template](../templates/operational-evidence.json) or an equivalent structured record. Track
expected and observed release identity/environment from an actual build or target receipt; do not use the
commit you intended to deploy as evidence of what ran. Each row identifies its metric, measurement window,
sample count/denominator and actual value, observation time, receipt time, scope and evidence reference.
Record missing evidence as missing; late, stale, wrong-version, wrong-environment or incomplete population
holds the affected row. Include observed negative-control result and its isolated test context; a simulated
control proves the detector under that scope, not production alert delivery.

Record approved aggregates only, with no raw customer traces, identifiers, tokens or payloads in the playbook,
public issues or test fixtures. Keep any permitted source receipt in the owner's authorized system and use an
opaque reference here. Log the observed version, result and next owner/gate in the existing release record.
Do not confuse a successful command, alert configuration, scheduled check or green status with a verified
observed outcome. Mark skipped/unavailable and insufficient data explicitly; never relabel them as no change.

## Decide

- PASS only when every required signal matches the predeclared thresholds, minimum sample, exact release
  and environment, reporting window and freshness, and its required isolated negative control detected the
  expected ordinary failure. No retrospective threshold change; re-plan openly and obtain independent
  review before a new check.
- HOLD the affected scope if a required signal/control is missing, unverified, insufficient, stale, late,
  out of bounds, wrong version or unavailable. Record the reason, last verified observation and next gate.
  Local/isolated evidence cannot replace observed release or provider/device evidence; label what was
  actually tested. An alerting or release action is not authorized by a passing evidence record.
- Separate an observed release outcome from a local control. The optional offline checker validates only
  the consistency/completeness of the supplied aggregate record. It does not authenticate receipts, check
  a real deployment, observe alerts, perform tests against a service, or grant a release.

## Pin the expected plan, then check the record

Before collecting data, the independent plan owner authors a **plan-only** JSON file with exactly these fields:
schema_version, scope, owner_ref, next_gate_ref, planned_at, window_start, window_end, expected_release,
expected_environment, and expected (the required signal rows). Copy only those planned fields from the
initialized template before any observations; no observed fields, check time or receipt values belong in the plan.
The reviewed expected rows include stable IDs, metric, unit, operator, threshold, minimum denominator, maximum
age and reporting delay, and the expected isolated-control result. Every value is part of the pin.

```bash
python3 -I scripts/check_operational_evidence.py --plan-digest path/to/independent-plan.json
```

Store the returned full SHA256 in the approved release record **before** measurement, outside the
observation file and under the reviewer's control. Do not generate the pin from a completed observation record,
trust a digest embedded in that record, or silently repin after an omission or threshold change. If the plan
must change, disclose that, independently reapprove and pin a new plan before a fresh measurement.
A checksum is an identity check, not an approval signature; the caller must retrieve the pin through the trusted
record. No tool can determine from these files alone when the authority actually approved the plan.

Run the checker on the already-collected, non-sensitive record with that independently retrieved pin:

```bash
python3 -I scripts/check_operational_evidence.py --expected-plan-sha256 "$APPROVED_PLAN_SHA256" path/to/record.json
```

The canonical digest uses UTF-8 compact JSON with keys sorted, exact parsed JSON number types, no trailing
newline, and expected rows sorted by unique stable ID. Expected-row order is not semantically significant;
reordering observed and control rows also does not change the result. Adding, removing or modifying any
expected signal, scope, owner/gate, planned timestamp, window, target commit or environment changes the pin.
The record must match the independently pinned plan, then satisfy the observations and controls.
The checker exits 0 only for a structurally complete in-bounds record; missing/wrong pin or any other
incomplete record returns HOLD (exit 2), including the unfilled template. It has no network or production
effects. Its success is record consistency, not operational verification.
The template is intentionally unfilled. Replace the sample threshold and metric with the approved project
requirement before observing results, and replace placeholder fields with opaque record references and timestamps.
For ratio metrics, provide the exact integer numerator and sample count as denominator; the checker recomputes
the ratio. The checker compares receipt-row references literally (case-sensitive) and rejects control reuse
against any release/positive observation or any other control. Different strings do not authenticate distinct
underlying receipts; an independent reviewer checks actual separation and source records. For a percentile or other non-ratio metric, set numerator to null and record the measured population
count, statistic and units (for example, p95-latency in ms). Each required signal has a predeclared expected
control result and a matching observed isolated control. The checker supports UTC timestamps to whole seconds,
nonnegative measures, ge/le comparisons, and ratio, ms, seconds, count or bytes units.

For cross-system operational imports, handoff, provenance and bounded tool comparisons, use the [operational data workflow practice](operational-data-workflow.md) alongside this existing gate. Date reflected: 28 December 2026.

## Measure delivery outcomes, not merge speed

Date reflected: 30 December 2026. For a product release, keep actual production artifact/revision, observed deployment time, failed or unplanned corrective deployment linkage, recovery readback and consequence in the existing release record. A PR creation-to-merge statistic cannot establish production change lead time. Measure within comparable product and release surfaces, and keep missing or unobserved records in the coverage report. Do not rank products on heterogeneous metrics or infer a quality improvement from deployment count.

The [DORA delivery measurement guide](https://dora.dev/guides/dora-metrics/) is a primary reference for change-to-production lead time, deployment frequency, recovery from failed deployments, change fail rate and deployment rework. Use only measures whose actual production-release populations and failure/restore records can be reconciled. A green deployment or local test does not establish a successful customer outcome.

For repeatable Python performance experiments, [Airspeed Velocity](https://github.com/airspeed-velocity/asv) (BSD-3-Clause) is an optional history tool, not a required dependency. First use the existing verification and paired-comparison receipts and the current benchmark runner. Where longitudinal history is genuinely missing, compare the exact original and candidate revisions on the same isolated machine/runtime, dependency pins and frozen workload, repeat interleaved runs, verify correctness independently, and retain results including failures, unavailable runs and resource measures. Report time distribution and uncertainty separately from actual billed expenditure. Adopt a new tool only after a bounded comparison demonstrates incremental value; no installation or new job is implied.
