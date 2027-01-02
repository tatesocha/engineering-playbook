# Engineering playbook

**How a small engineering team operates multiple AI coding agents while staying accountable for what ships.**

The playbook connects the cost of a decision to the evidence behind the change: scope it, build it, prove it, review it, release it, then check what actually happened. It grew out of small-team work on Volley, Onbrand, The Desk and Portwell. No product code lives here.

Date reflected: 1 January 2027. These are practices from a specific team, not authority to act in another organization's systems.

## Start here

| If you need to… | Read |
|---|---|
| Define the work and separate decisions from implementation | [Interview before building](practices/interview-before-building.md) · [agent harness](practices/agent-harness.md) |
| Coordinate agents without losing ownership | [Agent workflow](practices/agent-workflow.md) · [instruction files](practices/instruction-files.md) · [labels and triage](practices/labels-and-triage.md) |
| Verify a change and prevent repeated defects | [Testing](practices/testing.md) · [bug lifecycle](practices/bug-lifecycle.md) · [evidence contract](practices/evidence-contract.md) |
| Improve repeated workflows using measured evidence | [Evidence-gated learning](skills/evidence-gated-learning/SKILL.md) |
| Decide who may merge, what may ship and when to stop | [Merging and production](practices/merging-and-production.md) · [deploy and rollback](practices/deploy-and-rollback.md) |
| Keep outcomes visible after release | [Operational evidence](practices/operational-evidence.md) · [incidents](practices/incidents.md) · [records that update](practices/records-that-update-themselves.md) |

## Evidence of the practice

**[From bug report to verified production fix](case-studies/06-from-bug-report-to-verified-production-fix.md).** An owner reported that a public research portal still showed an earlier edition after an approved source merge. The release was not complete. After the authorized publication step, independent readback matched all seven PDFs and four downloads at the public URLs. The case shows the report, investigation, evidence, release decision and observed outcome, including what remained unverified.

Read the other [product case studies](case-studies/) for design trade-offs. The [public evidence baseline](case-studies/evidence/2026-11-30-30-day-baseline.md) supports longitudinal measurement; it is not product-quality evidence. Paying-customer application outcomes and verified reductions in engineering spend remain a separate evidence priority.

## How the pieces fit

```mermaid
flowchart LR
  A[One owner and standard] --> B[Build and test]
  B --> C[Independent evidence review]
  C --> D{Authorized risk gate}
  D -->|hold| B
  D -->|approved| E[Merge exact candidate]
  E --> F[Release decision]
  F --> G[Observe outcome]
  G -->|defect or changed condition| A
```

1. A tracked item has a verifiable premise, named owner and testable standard.
2. A builder makes a scoped change; a separate reviewer examines the exact candidate.
3. Required checks and authorization govern the merge. A new organization defaults to a separately authorized merger.
4. A merge is not proof of deployment or customer acceptance. Record the exact release, outcome and any remaining hold.
5. A defect gets its own fail-first repro and property test. Audit equivalent paths, fix confirmed variants and retain the proof.

## Across the playbooks

One evidence loop connects the disciplines. Each playbook owns its part; the evidence and decision record travel with the work.

- [Research](https://github.com/tatesocha/content-research-playbook) establishes the question, sources, measurable premise and limits.
- [Design](https://github.com/tatesocha/design-skills) turns that premise into a coherent interaction or visual argument, with alternatives and reviewable proof.
- Engineering scopes the selected work, tests the exact change, obtains independent review and required approvals, then verifies the release and its observed outcome.
- Research and content revisit the claim against those outcomes. Approved evidence feeds publication drafts; actual distribution and measured results inform a new hypothesis. Record what changed, what remains unknown and the next decision; the [product decision contract](https://github.com/tatesocha/product-management-playbook/blob/main/docs/decision-contract.md) preserves this continuity without creating a second queue.

## Layout

| Collection | Purpose |
|---|---|
| [Practices](practices/) | How the team scopes, coordinates, reviews, verifies, ships and follows through |
| [Case studies](case-studies/) | Why the rules exist; measured outcomes where established |
| [Templates](templates/) and [portable evidence](practices/evidence-contract.md) | Bring the same accountability into an existing repository |
| [Skills](skills/) and [plugin](.claude-plugin/) | Optional ways to apply the practices in existing agent workflows |
| [Scripts](scripts/) and [tests](tests/) | Offline checks of the supplied evidence and repository integrity |
| [Technical guides](guides/) | Supporting primers; not required for adopting the operating model |

For installation, definitions, diagrams, artifact index and technical background, see the [complete reference](REFERENCE.md).

## Portable evidence and continuity

Start from an existing tracked item, not a second queue. Use the [shared evidence contract](practices/evidence-contract.md) for the exact candidate, independent review, cross-tool handoff and next owner. The [artifact reference](REFERENCE.md#portable-evidence-and-continuity) lists every supported template and validator. For cross-system data handoffs and bounded candidate comparisons, use the [operational data workflow skill](skills/operational-data-workflow/SKILL.md).

## Bug hunt

The [review skill](skills/bug-hunt/SKILL.md) is optional; its purpose here is authorized, read-only code quality review and retained evidence. Its existing usage, credit and sample remain in the [reference](REFERENCE.md#bug-hunt). Use it within the repository owner's scope and permissions.

## Principles

1. **Write the standard before starting.** Each piece of work says what done looks like.
2. **Verify the premise.** Check the claim the work rests on before acting on it.
3. **Gates are checklists, not opinions.** Each gate line is checked and quoted.
4. **Count by state.** Every closeout reports closed, open, built but not wired, partially built, killed (with who decided), and fell off (named, never silent).
5. **Keep decisions in one place.** Decisions go to a single decision queue with one recommended option and a reason.
6. **Enforce in configuration, explain in prose.** A rule a script can check belongs in a hook, a permission rule, or CI; the docs say why.
7. **Records update when work lands.** A merge, deploy, applied migration, or shipped build updates the records that depend on it in the same step, by code, and a person checks the result ([records update when work lands](practices/records-that-update-themselves.md)).

## Glossary

See the [complete glossary](REFERENCE.md#glossary). A proof record identifies the original failing revision and fixed passing revision (and artifact identities where applicable), identical recorded reproduction conditions except the intended change, and the walk outcome. See [bug lifecycle](practices/bug-lifecycle.md#prove).

## Checks

```bash
cd ~/engineering-playbook
python3 -I scripts/check_links.py
python3 -m unittest discover -s tests -t .
```

CI runs both on every pull request. Local evidence does not waive a required repository check or approval.

## Security

Report a vulnerability in this repository's scripts as [SECURITY.md](SECURITY.md) explains. Changes are listed in [CHANGELOG.md](CHANGELOG.md).

## Licence

[MIT](LICENSE). Existing third-party credits and licenses are preserved in the [reference](REFERENCE.md#licence) and relevant skills.

## Dates

Every practice and case study records the date it reflects. Check it before relying on a rule.
