# Labels and triage

How work is labelled so people and agents sort it the same way, and which labels a pipeline sets so nobody can set them by hand.

Date reflected: 12 November 2026. Diagram corrected for the medium tier on 1 December 2026. Rule 6 extended with the closing keyword on 11 December 2026.

## Taxonomy

| Dimension | Where it lives | Values | Set by | Drives |
|---|---|---|---|---|
| Type | Pull request body line `**Type:**` | bug, feature, chore | Author; the pipeline copies it to a label | Which checklist the [proof gate](../case-studies/02-proof-gate.md) applies |
| Risk | Pull request label | low, medium, high | Pipeline only, from changed paths and size | Who merges ([case study 3](../case-studies/03-risk-tiered-merge.md)) |
| Walk tier | Pull request description | 1, 2, 3 | Author at merge | The post-cut walk list ([case study 1](../case-studies/01-release-cut-policy.md#quality-before-and-after-a-release)) |
| Owner | Tracker label and assignee | One owner label, one assignee | Set at creation | Who is accountable, person or agent |
| Surface | Tracker label group | App, Landing, Journal, Web app (untagged means App) | Set at creation | Which deploy target changes |
| Stage | Tracker label | Discover, Validate, Build, Launch, Evaluate, Iterate | Item owner | Required before In Progress |
| Outcome | Tracker label | One of the product's outcome labels | Item owner | Required before In Progress |
| Chunk | Tracker label | Chunk 1 to 3 | Planning owner | Which block of the cycle |
| Impact, urgency | Tracker fields | 1 to 5 each | Item owner, reviewed in the weekly sweep | Ordering; reasoning written next to the score |

## Rules

1. **One owner per item, and every item assigned.** Agents share one tracker account, so when an agent owns an item the assignee is that account and the owner label names the agent. An unassigned item is a bug in the board: in November 2026 many items had no assignee, project, or cycle, which is why assignment at creation became a rule.
2. **Tag at creation.** Surface, owner label, and assignee are set when the item is created.
3. **Stage and outcome before In Progress.**
4. **Status matches reality.** An item closes only when its pull request is merged and its proof record is attached, or its decision is recorded.
5. **Risk is never set by the author.** The pipeline sets it, so a risky change cannot be talked down.
6. **The tracked item id is in the pull request title or branch,** set before the pull request opens, and the description carries a closing line (`Fixes ABC-123`) so the merge closes the item. A pull request that does only part of an item, or fixes a bug (which closes on its proof record, rule 4), writes `Part of ABC-123` instead and keeps the id out of its title and branch, which links without closing. The merger checks the item's status after merge, because the tracker's merge rule is set per team and fails silently when unset ([records update when work lands](records-that-update-themselves.md#tracked-item-closes-on-merge)).

## How an item moves

```mermaid
flowchart LR
  C[Item created] --> T[Owner, assignee, surface]
  T --> S[Stage and outcome]
  S --> Q[Cycle and chunk]
  Q --> IP[In progress]
  IP --> PR[Pull request: type line, item id]
  PR --> R{Risk label from pipeline}
  R -->|low| AM[Auto-merge after required checks]
  R -->|medium| MM[Agent merges after the sweep]
  R -->|high| RV[Human review]
  AM --> D[Done with proof record]
  MM --> D
  RV --> D
```

## Labels the pipeline sets

| Label | Values | Source |
|---|---|---|
| `type: bug`, `type: feature`, `type: chore` | From the `**Type:**` line or `## Type` heading in the body | Label workflow |
| `risk: low`, `risk: medium`, `risk: high` | From changed paths, size, and app-code paths | Risk workflow |
