# Contract testing and dependency compatibility

A passing mock proves behavior against the mock. It is not evidence that the deployed consumer, provider or data store agrees with that contract.

## Release evidence by level

| Level | What ran | What it can establish |
|---|---|---|
| Synthetic | In-process or fixture-backed stand-ins | Deterministic contract cases, error/unknown handling, intended behavior. |
| Disposable real dependency | The actual dependency engine at a pinned supported version, isolated using fictional data and no production credentials | Protocol, persistence, serializer, restart, migration and version-pair behavior for that engine and configuration. |
| Independently observed provider | An authorized isolated provider test tenancy, actual dated API version and separately read-back outcome | A specific provider interaction at the observed time, tenant and version. |
| Deployed observation | A separately authorized target, deployed artifact identity and read-back probe | The named release and probe only. |

Record unavailable levels as NOT_RUN with the reason. Never upgrade a synthetic or disposable result into independent provider or deployment evidence. An HTTP success, provisioned test tenant, passing fixture or provider documentation alone is not observed outcome evidence.

## Build the version-pair matrix first

1. Enumerate supported consumer/provider, schema and engine versions; pin artifact digests, runtime, dependency version and configuration. State which pairs are supported, deliberately unsupported, or untested. A floating tag or unknown version is not a pin.
2. Cover old consumer→old provider, old→new, new→old, new→new wherever the rollout can produce those combinations. Include the previous supported data/schema state, newly written data, and expected compatibility disposition per pair. If a pair cannot occur, document why; if it can occur but was not tested, hold promotion rather than silently skip it.
3. Test actual public entry points using representative fictional requests. Assert accepted results, rejected incompatible input and explicit unknown/unavailable state. Check durable read-back separately from returned status. Include independent expectations and a deliberate failing control demonstrating the test would notice a wrong result. Preserve existing contract suites.
4. Run a disposable real dependency when the change depends on its behavior, not merely on its interface. Use the pinned engine with isolated storage, synthetic seed, deterministic setup and teardown, and no production data or external side effects. Recreate from a clean start; verify the actual version and artifact from the running dependency, not the request to start it.
5. Rehearse a restart using the same disposable persisted data, a mixed-version transition, and the approved rollback/forward-fix path. Verify that old and new readers interpret supported records correctly, accepted writes remain intact, unavailable observations remain unknown, and any deliberately unsupported path is blocked. Check both direction and actual read-back after transition. Do not label a code rollback a data rollback.
6. Record each required row's actual execution, exit/result, expected vs observed disposition, observed artifact/runtime/dependency identity, evidence hash and review. Duplicate or missing required rows do not count as coverage; do not average a failed required row into a passing total. Keep the release HOLD if any required row is failed, unexpected or not run, or if its identity is unknown.

## Closing the gate

Keep the fixture, expected dispositions and raw receipts separate from the code under test. An independent reviewer verifies the exact candidate and reruns representative rows and the negative control. Use the [version-pair evidence receipt](../templates/version-pair-evidence.md). This practice does not authorize provider interaction, a deploy, migration, production write or rollback; use the existing approval rules in [deploy and rollback](deploy-and-rollback.md). A local rehearsal is not a live release.

For cross-system operational imports, handoff, provenance and bounded tool comparisons, use the [operational data workflow practice](operational-data-workflow.md) alongside this existing gate. Date reflected: 28 December 2026.
