> **Date reflected:** 30 December 2026. This is the complete pre-reorganization README, retained as a reference. The current [README](README.md) and dated practice updates govern adoption; historical merge examples below do not grant permission.

# Engineering playbook

How a small product team scopes, gates, reviews, releases, and hands off work between people and AI agents, plus a read-only bug-hunt review that runs against any repository. Policies, case studies, and the review are written from running them on Volley, Onbrand, The Desk, and Portwell.

No product code lives here.

## Layout

| Path | What it holds |
|---|---|
| [`practices/`](practices/) | Standing rules. Shipping: [merging and production](practices/merging-and-production.md), [deploy and rollback](practices/deploy-and-rollback.md), [testing](practices/testing.md), [dependencies](practices/dependencies.md). Running: [incidents](practices/incidents.md), [secrets](practices/secrets.md), [bug lifecycle](practices/bug-lifecycle.md), [labels and triage](practices/labels-and-triage.md). Agents: [agent workflow](practices/agent-workflow.md), [agent harness](practices/agent-harness.md), [instruction files](practices/instruction-files.md), [interview before building](practices/interview-before-building.md). Records: [records update when work lands](practices/records-that-update-themselves.md) |
| [`case-studies/`](case-studies/) | Why each rule exists, with the trade-offs: [1 release cut](case-studies/01-release-cut-policy.md), [2 proof gate](case-studies/02-proof-gate.md), [3 risk-tiered merge](case-studies/03-risk-tiered-merge.md), [4 read-only agent bridge](case-studies/04-meeting-room-agents-and-bridge.md), [5 agent skills and CI spend](case-studies/05-agent-workflow-skills-and-cost.md) |
| [`guides/`](guides/) | Technical primers: [embeddings and loss for clothing](guides/embeddings-for-clothing.md) |
| [`skills/bug-hunt/`](skills/bug-hunt/SKILL.md) | The bug-hunt review: procedure, 13 bug-class checklists, report template, the surface-map and dependency-advisory scripts, and a [sample run](skills/bug-hunt/examples/sample-report.md) |
| [`skills/operational-data-workflow/`](skills/operational-data-workflow/SKILL.md) | Cross-system data contracts, reconciliation, durable handoff, independent verification and bounded learning tooling |
| [`templates/`](templates/) | Files to copy into a product repo: PR and bug templates, a starter `CLAUDE.md`, decision record, postmortem, Dependabot config |
| [`scripts/`](scripts/) | Repo checks: [`check_links.py`](scripts/check_links.py) |
| [`tests/`](tests/) | Unit tests for the scripts and the skill's structure |
| [`.claude-plugin/`](.claude-plugin/) | Makes the repo installable as a Claude Code plugin |

## Bug hunt

A white-box bug and security review. It maps the attack surface with a deterministic script, hunts by bug class along source-to-sink paths, kills false positives with a seven-question gate, re-checks every dismissal, and writes a severity-ranked report with file:line, a failing-test idea, and a fix per finding. It reads; it never edits, commits, pushes, or calls production. Method adapted from [Claude-BugHunter](https://github.com/elementalsouls/Claude-BugHunter) (MIT and CC BY 4.0), rewritten for source review.

**Run it as a plugin.** In Claude Code:

```text
/plugin marketplace add tatesocha/engineering-playbook
/plugin install engineering-playbook@tatesocha
```

Then, from the repository you want reviewed:

```text
/engineering-playbook:bug-hunt full
/engineering-playbook:bug-hunt diff since main
```

**Run it from a clone,** with no plugin install:

```bash
git clone https://github.com/tatesocha/engineering-playbook ~/engineering-playbook
cd ~/code/your-repo   # the repository to review
claude "Run the bug hunt in ~/engineering-playbook/skills/bug-hunt/SKILL.md against this repo, full mode."
```

**Run the scripts only,** without a model (Python 3.9+, standard library):

```bash
python3 -I ~/engineering-playbook/skills/bug-hunt/scripts/map_surface.py ~/code/your-repo
python3 -I ~/engineering-playbook/skills/bug-hunt/scripts/map_surface.py ~/code/your-repo --since main --json
python3 -I ~/engineering-playbook/skills/bug-hunt/scripts/dep_audit.py ~/code/your-repo   # sends package names and versions to npm and PyPI
```

To see what a finished run looks like first, read the [sample report](skills/bug-hunt/examples/sample-report.md) for the made-up repo next to it.

Reports go to `~/.bug-hunt/<repo>/`, outside every repository, so findings about a private repo never land in this public one. Each report ends with the commit it reviewed; pass that commit as `--since` on the next run to review only what changed.

## Portable evidence and continuity

Use the [shared evidence contract](practices/evidence-contract.md) to keep scope, execution proof, independent review and cross-tool handoff tied to the same immutable revision. Start from the existing tracked work item rather than a new queue.

| Practice | Portable artifact |
|---|---|
| [CI parity and verification receipts](practices/ci-parity.md) | [Verification receipt](templates/verification-receipt.json) |
| [Cross-tool checkpoint contract](practices/agent-harness.md#cross-tool-checkpoint-contract) | [Checkpoint ledger](templates/checkpoint-ledger.json) |
| [Frozen evaluation evidence](practices/testing.md#frozen-evaluation-evidence) | [Evaluation manifest](templates/evaluation-manifest.json) |
| [Contract/dependency compatibility](practices/contract-testing.md) | [Version-pair receipt](templates/version-pair-evidence.md) |
| [Performance and operational coverage](practices/operational-evidence.md) | [Operational evidence](templates/operational-evidence.json) |
| [Component catalog and acceptance trace](practices/component-catalog.md) | [Component catalog](templates/component-catalog.json) |
| [Operational data workflow](practices/operational-data-workflow.md) | [Candidate adoption receipt](templates/operational-data-adoption.md) |
| [Product and subscription analytics](practices/product-analytics.md) | [Fixed-duration trial aggregate receipt](templates/product-analytics-trial-receipt.json) |

For cross-system operational data or workflow-tool adoption, invoke `/engineering-playbook:operational-data-workflow` in Claude Code, or use [the skill in a clone](skills/operational-data-workflow/SKILL.md) with another coding agent. It pairs existing evidence contracts with bounded candidate comparisons, not a dependency install.

The standard-library validators are offline and optional; their output checks supplied record consistency, not evidence authenticity or release authority. No new platform or paid tool is required.

## How the pieces fit

```mermaid
flowchart LR
  A[Tracked item, premise verified] --> B[Pull request]
  B --> C{Risk tier from pipeline}
  C -->|low| D[Merges once checks pass on the head]
  C -->|medium| M[Agent merges after the sweep]
  C -->|high| E[Human review]
  D --> F[Sprint close]
  M --> F
  E --> F
  F --> G[Pre-cut sweep and bug hunt in diff mode]
  G --> H{Go / no-go gate}
  H -->|go| I[Cut, release notes, post-cut walk]
  H -->|hold| F
  G -->|finding| J[Bug lifecycle: failing repro, fix, proof]
  J --> B
```

## Principles

1. **Write the standard before starting.** Each piece of work says what done looks like.
2. **Verify the premise.** Check the claim the work rests on before acting on it.
3. **Gates are checklists, not opinions.** Each gate line is checked and quoted.
4. **Count by state.** Every closeout reports closed, open, built but not wired, partially built, killed (with who decided), and fell off (named, never silent).
5. **Keep decisions in one place.** Decisions go to a single decision queue with one recommended option and a reason.
6. **Enforce in configuration, explain in prose.** A rule a script can check belongs in a hook, a permission rule, or CI; the docs say why.
7. **Records update when work lands.** A merge, deploy, applied migration, or shipped build updates the records that depend on it in the same step, by code, and a person checks the result ([records update when work lands](practices/records-that-update-themselves.md)).

## Glossary

| Term | Meaning |
|---|---|
| Cut | A release build taken from main on the cadence in [case study 1](case-studies/01-release-cut-policy.md). |
| Sweep | The scheduled pass over open work before a cut: unresolved blockers, skipped checklists, medium-risk merges. |
| Walk | Running a change by hand in a simulator (Tier 1) or on a device (Tier 2) and recording pass or fail per row. |
| Cannot be simmed | A step only a real device, account, purchase, push, or camera can exercise. Never counted as verified. |
| Proof record | Fixing commit, failing repro before, passing repro after, and the walk outcome. Required to close a bug. |
| Risk tier | `low`, `medium`, `high`, set by the pipeline from changed paths and size. Decides who merges. |
| Reproof | Re-running a bug's repro on the fixed build after merge. |
| Bug family | Bugs that share one root cause, tracked as one item and scored by weight times fan-out ([bug lifecycle](practices/bug-lifecycle.md#bug-families)). |
| Fan-out | The number of other places a bug family's cause is likely to appear. |
| New-user check | A walk of the product as a brand-new account, with empty, loading, failure, and large-text screens, before each release ([testing](practices/testing.md#new-user-check-before-each-release)). |

## Checks

```bash
cd ~/engineering-playbook
python3 -I scripts/check_links.py
python3 -m unittest discover -s tests -t .
```

CI runs both on every pull request (`.github/workflows/checks.yml`).

## Security

Report a vulnerability in this repository's scripts as [SECURITY.md](SECURITY.md) says. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE). The bug-hunt method credits Claude-BugHunter, also MIT for code and CC BY 4.0 for content.

## Dates

Each document states the date it reflects. Policies were written in November 2026 and change as they are run. Check the date before relying on a rule.
