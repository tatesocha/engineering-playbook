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

Replace every `<...>` and delete lines that do not apply. A template line nobody fills in is a checklist line nobody checks.
