# Component catalog and acceptance trace

Date reflected: 27 December 2026.

Keep one small machine-readable catalog next to the code in each product repository. Start with the components that could block a release, a rollback or an operational handoff. A catalog is not a new portal, an inventory of every file, or permission to contact a service.

Copy the [component catalog template](../templates/component-catalog.json) into a product repository, remove the fictional example and fill in real observations. Keep internal infrastructure references in their own authorized repository; do not copy account IDs, credentials, customer data or private endpoints into a public playbook.

## The minimum record

| Field | What it means |
|---|---|
| Component ID, purpose and owner | A stable, unique identifier; one person or accountable team/role; one sentence about what it does. An unknown owner is a handoff blocker, not an empty field to overlook. |
| Source | Repository reference, path and exact current commit. This is the version in the catalog's declared scope, not a branch name pretending to be immutable. |
| Build | Separately observed artifact/version reference, the source commit it was built from and the evidence. If not observed, record the reason. |
| Runtime | One entry per relevant environment. Record the observed runtime version, source commit, artifact reference, observation time and receipt. If unavailable, leave those values null and state the hold. A missing runtime list is a declared catalog-readiness hold, not a release claim. For a library with no independent runtime, record and resolve the applicability in the handoff rather than invoking the readiness mode. Never infer a production version from main or a build tag alone. |
| Dependencies | Other catalog component IDs. Model external dependencies as separate records with an accountable owner; a dependency does not mean it has been tested or granted access. |

A source/build/runtime mismatch can be legitimate (a merged change not yet deployed). Keep all three observations and their timestamps, flag drift, and give the next readback to the owner. Never replace known deployed evidence with an intended revision. A version reference is useful only when someone can read back the exact artifact and its provenance.

## Decision and requirement trace

Keep decisions in the existing [decision record template](../templates/decision-record.md). Add each record's stable ID, component, reference, status and the earlier decision IDs it supersedes. Do not edit the old decision to make history agree with the new one; a superseded decision points to its replacement in the trace. Proposed decisions do not supersede accepted ones.

One requirement row contains a stable ID, component ID, requirement sentence, explicit acceptance criterion, referenced decision IDs, required verification scopes and test records. Each test records a stable reference to the actual test, its scope, result, evidence reference, source commit and, where applicable, exact build/runtime identity and observation time.

Use these dispositions:

- **Hold:** proof missing, failed, skipped, stale, running on a different version, or unavailable. Name the missing boundary and owner action.
- **Verified:** every required scope has a passing trace against the current catalog source, and runtime-scoped tests bind to an observed matching current source/build/runtime. Record the actual evidence; a label cannot turn a local result into a hosted/device/provider result. Verified is only the named requirement and scopes, not authorization to merge, deploy or spend.

One trace can cover several tests. A repeat at a new version requires fresh evidence; history stays in the test runner or release record. If a requirement changes, re-evaluate acceptance and record the changed trace before claiming completion. Keep the [testing](testing.md) and [bug lifecycle](bug-lifecycle.md) rules; tracing a test is not a substitute for the fail-first reproduction, property checks and end-to-end proof those rules require.

## Update and check

- Source change: update the affected source reference, dependency and decision rows, and hold stale requirement traces.
- Build: attach the actual artifact receipt and source identity only after build verification.
- Runtime deployment or readback: update only the observed environment and actual receipt; reconcile differences rather than silently advancing the live pointer.
- Acceptance: record the exact versioned test receipt and scopes; hold or resolve the requirement as evidence changes.
- Retirement: explicitly remove or replace dependent references, map superseded decisions, and retain prior history in revision control.

The person responsible for the change checks the record after the corresponding operation, following [records update when work lands](records-that-update-themselves.md). Start with a manual readback and add automated checks only where a real repository has the source of truth.

The optional standard-library [catalog checker](../scripts/check_component_catalog.py) validates the record offline:

```sh
python3 -I scripts/check_component_catalog.py templates/component-catalog.json
```

An untraced component or one without a runtime declaration is counted as a hold. Exit 0 means the document is structurally coherent, even if it reports holds. Exit 1 means malformed or inconsistent records. Future-dated evidence is invalid; the checker uses the UTC wall clock by default, and permits a past `--as-of` for reproducible historical checks. A same-version observation can still become stale: pass a maximum evidence age chosen for the specific handoff, based on its operational risk. The check measures the age of the observation (readback or test), not time since the artifact was first built. It does not assume that an observation timestamp is a deployment or creation timestamp.

For the optional consistency gate, independently freeze and review the expected component IDs, runtime environments, requirement IDs and required scopes **before** evaluating the catalog. For example, an owner-reviewed scope file might contain:

```json
{
  "components": {
    "example-worker": {
      "environments": ["preview"],
      "requirements": {"REQ-EXAMPLE-001": ["local", "runtime"]}
    }
  }
}
```

```sh
python3 -I scripts/check_component_catalog.py component-catalog.json \
  --require-ready --expected-scope reviewed-scope.json --max-age-hours 24
```

`--require-ready` requires both that independently prepared scope file and a positive finite maximum observation age (at most 365 days). The age above is illustrative, not a universal threshold. It rejects inventory mismatch (even omitted scopes), future dates, stale evidence, and any recorded hold. A catalog-generated scope file is not independent; the checker cannot authenticate who reviewed it. An exit 0 here means **declared scope and freshness consistency only**, not release readiness. The checker does not open references, contact providers, prove ownership, verify receipts, grant deployment authority, or replace actual checks. A human independently reviews evidence and scope, including omitted dependencies or test cases; maintain the real release gates. Keep a validator failure blocking claims about this catalog, not unrelated product work.

A required scope is not a per-environment test inventory. Two declared runtimes and one test of that scope do not prove both runtimes were tested. Where the requirement needs each environment or version pair, enumerate the exact cases in an independently pinned [verification plan](ci-parity.md) or [compatibility matrix](contract-testing.md), and keep promotion held for any missing observation.
