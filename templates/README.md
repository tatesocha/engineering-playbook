# Templates

Copy these into a product repository. Each one puts a playbook rule where the work happens, so the rule is applied without anyone opening the playbook.

| Template | Copy to | Puts in place |
|---|---|---|
| [pull_request_template.md](pull_request_template.md) | `.github/pull_request_template.md` | The [proof gate](../case-studies/02-proof-gate.md) checklist on every PR |
| [bug.md](bug.md) | `.github/ISSUE_TEMPLATE/bug.md` | Intake for the [bug lifecycle](../practices/bug-lifecycle.md) |
| [CLAUDE.starter.md](CLAUDE.starter.md) | `CLAUDE.md` (and point `AGENTS.md` at it) | A starter [instruction file](../practices/instruction-files.md) |
| [decision-record.md](decision-record.md) | `docs/decisions/NNNN-<slug>.md` | One record per decision, for principle 5 in the [README](../README.md#principles) |
| [postmortem.md](postmortem.md) | `docs/incidents/YYYY-MM-DD-<slug>.md` | The write-up the [incident guide](../practices/incidents.md) asks for |
| [dependabot.yml](dependabot.yml) | `.github/dependabot.yml` | The update cadence in [dependencies](../practices/dependencies.md) |

For the text templates above, replace every `<...>` and delete lines that do not apply. Keep strict JSON fields intact; use documented null or HOLD values. A template line nobody fills in is a checklist line nobody checks.

## Portable evidence records

| Template | Purpose |
|---|---|
| [verification-receipt.json](verification-receipt.json) | Frozen expected test inventory and boundary-specific execution evidence |
| [checkpoint-ledger.json](checkpoint-ledger.json) | Metadata-only cross-tool owner, source and blocker handoff |
| [evaluation-manifest.json](evaluation-manifest.json) | Frozen split, case IDs, labels, scorer and replay/mutation inventory |
| [paired-evaluation-manifest.json](paired-evaluation-manifest.json), [paired-evaluation-receipt.json](paired-evaluation-receipt.json) | Private experiment record (fictional examples) | Optional frozen paired instruction comparisons in the [existing testing gate](../practices/testing.md#blinded-paired-instruction-comparisons-optional) |
| [learning-candidate.md](learning-candidate.md) | Optional private learning review packet attached to the existing decision record |
| [version-pair-evidence.md](version-pair-evidence.md) | Compatibility, actual readback, restart and rollback evidence |
| [operational-evidence.json](operational-evidence.json) | Predeclared thresholds, expected observations and isolated controls |
| [component-catalog.json](component-catalog.json) | Owner, source/build/runtime and requirement-to-test trace |
| [operational-data-adoption.md](operational-data-adoption.md) | Native versus candidate comparison, named authority and exact adoption gate |
| [product-analytics-trial-receipt.json](product-analytics-trial-receipt.json) | Frozen read-only fixed-duration trial aggregate, maturity and transaction reconciliation |

See the [shared evidence contract](../practices/evidence-contract.md). These templates are fictional or intentionally incomplete; a structural pass is not actual execution or a release authorization.
