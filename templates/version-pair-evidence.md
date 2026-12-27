# Version-pair evidence receipt (template)

Use one receipt per candidate. Placeholders are not evidence. Mark every required row PASS, FAIL, HOLD or NOT_RUN; no blank status. Example pairs below are illustrative, not run results.

- Candidate full commit / artifact digest:
- Previous approved artifact digest:
- Runtime / OS / architecture / pinned dependency engine or API version:
- Actual observed running version and observed artifact identity:
- Source of identity and UTC observation time:
- Fixture and independent expected-disposition manifest digest:
- Test entry point and exact invocation (no credentials):
- Isolation and synthetic data boundary:
- Evidence level (SYNTHETIC / DISPOSABLE_REAL_DEPENDENCY / INDEPENDENTLY_OBSERVED_PROVIDER / DEPLOYED_OBSERVATION):
- Owner authorization reference for any external dependency action (or NONE):

| Required pair or transition | Expected disposition / persisted outcome | Actual disposition / independent read-back | Observed identity / evidence reference (hash + path) | Status / reason |
|---|---|---|---|---|
| old consumer → old dependency | | | | NOT_RUN |
| old consumer → new dependency | | | | NOT_RUN |
| new consumer → old dependency | | | | NOT_RUN |
| new consumer → new dependency | | | | NOT_RUN |
| restart with existing isolated data | | | | NOT_RUN |
| mixed-version transition | | | | NOT_RUN |
| rollback or forward-fix rehearsal | | | | NOT_RUN |
| deliberately wrong expected-result control | | | | NOT_RUN |

Add required rows for actual supported combinations. Explicitly distinguish impossible combinations (with documented rationale) from possible but untested combinations. For the negative control, PASS means the test demonstrably rejected the deliberately wrong expectation, not that the invalid case succeeded.

- Input fixture unchanged / retained tests:
- Actual accepted/rejected/unknown results and data read-back:
- Independent reviewer, exact SHA, rerun rows and result:
- What was not verified (provider, device, hosted CI, deployment, migration, etc.):
- Release state: HOLD until every required row is accounted for, independently verified as applicable, and approval recorded.
- Next action and owner:

A receipt is a record, not an authorization. Keep raw evidence separately; do not store secrets, private customer records or production credentials here.
