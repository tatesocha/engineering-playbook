# Case study 3: Risk-tiered auto-merge

**Date reflected:** 2 November 2026, with the 27 November and 24 December 2026 updates below
**Context:** Volley. Pull requests come from people and from AI agents. Most changes are small. A few touch data, security, or money.

## Problem

Every pull request waited for a human, even trivial ones, so the review queue grew. But auto-merging everything would let a risky change land unseen. The team needed a rule that sorts changes by risk and merges only the safe ones.

## Policy

A workflow labels each pull request by risk from its changed files and size.

**Low risk** merges automatically once all required checks pass.

**High risk** waits for a human review. A change is high risk if it:

- changes a database migration,
- changes access rules or authentication,
- changes the deployment or CI workflows,
- changes secrets or environment settings,
- changes payments,
- changes server functions or infrastructure,
- changes dependency manifests or lock files,
- is larger than 300 lines or touches more than 10 files (400 lines since 27 November), or
- comes from a fork.

**Medium risk** (added 2026-11-03) is a change that is not high risk but touches application code. An agent merges it after the pre-cut sweep, not automatically, so it gets a second look before it reaches the release cut.

The author does not set the risk label. The workflow does, so the label cannot be talked down.

## Update, 27 November 2026: default high, and a classifier the PR cannot edit

Two holes were closed after a review of the workflow itself.

1. **Paths default to high.** The first version listed sensitive paths and treated everything else as low, so scripts, workers, server routes, and new top-level folders auto-merged with no human. The rule now names the only low and medium paths and everything else is high:
   - low: `docs/**`, `tests/**`, and Markdown outside `.github/` and `.claude/` (`CLAUDE.md` and `AGENTS.md` are high, because they steer agents);
   - medium: application UI code;
   - high: every other path, including `.github/`, `.claude/`, scripts, workers, database folders, server route handlers, and package or lock files.
   A pull request takes the worst tier of its paths, a rename counts its old path too, and the size triggers are over 400 changed lines or over 10 files.
2. **The classifier runs from the base branch.** A workflow triggered by `pull_request` runs the copy of itself inside the pull request, so a PR could edit the risk rules and label itself low. The classifier now runs on `pull_request_target`, which runs the base branch's copy, and it never checks out or runs PR code: it only reads the file list through the GitHub API. If the file list cannot be read, it fails and clears `risk: low` and auto-merge rather than guessing.

Medium-risk changes now auto-merge only with a `sweep: clean` label and a `Proof:` line in the body; high risk never auto-merges.

## Update, 24 December 2026: the merge bar is a local run

The policy and flow on this page record the rule as first written. The bar for "checks pass" is now the checks run locally on the pull request's head commit, with the result quoted ([testing](../practices/testing.md#every-change), rule 3). GitHub's auto-merge, where it is on, still waits for the hosted checks the repository requires; a low-risk change whose local run passed can also be merged by an agent ([merging and production](../practices/merging-and-production.md#merging), rule 1).

## Update, 30 December 2026: portability and evidence

The historical team policy above is not a default for another organization. Start with separate review and an authorized separate merger. A narrow author-initiated merge class requires explicit standing owner authorization for that repository and tier, exact-candidate independent non-author review, all required checks, and a predeclared measured reliability cohort with follow-up and revocation criteria. The original policy and its trade-offs remain as historical context. See [merging and production](../practices/merging-and-production.md#merging) and the [public evidence baseline](evidence/2026-11-30-30-day-baseline.md). No autonomous reversal-rate claim is currently established.

## Flow

```mermaid
flowchart TD
  P[Pull request opened] --> T[Risk workflow reads files and size]
  T --> R{Any high-risk trigger?}
  R -->|yes| H[Label: risk high]
  R -->|no| A{Touches application code?}
  A -->|no| L[Label: risk low]
  A -->|yes| MD[Label: risk medium]
  L --> C1{Required checks pass?}
  C1 -->|yes| M[Auto-merge]
  C1 -->|no| F[Fix, do not skip checks]
  MD --> SW[Agent merges after the pre-cut sweep]
  H --> HR[Human review]
  HR --> MM[Merge by a person]
```

## Rules that go with it

- Never skip, disable, or quarantine a test to get green.
- Never merge a high-risk change automatically.
- A pull request that changes a screen opens ready for review. Its device walk runs after merge and is tracked. A walk that fails becomes a bug item. Walks never hold a merge (see [merging and production rules](../practices/merging-and-production.md)).
- Dependency bumps from automated tools are reviewed under the same tiers. Lock-file changes are high risk.

## Trade-offs

- Low-risk changes reach the main branch with no human look. The cut review has to cover them, which is why the release policy requires a walk of the cut.
- The size thresholds are blunt. A large generated change can be high risk for size alone, which is intended but occasionally annoying.
- A keyword or path rule can miss a risk. The list is reviewed when a change slips through.

## Measures

Counted from workflow labels and the revert-rate job, never estimated. Case-specific product outcome counts remain unavailable; the [30-day public playbook baseline](evidence/2026-11-30-30-day-baseline.md) reports a separate measured population and a prospective outcome collection method. It does not establish this case study’s effectiveness.

| Measure | Source |
|---|---|
| Pull requests labelled low, medium, and high, by month | Risk workflow labels |
| High-risk changes that got a human review | Merge records |
| Revert rate after low-risk merges | Weekly revert-rate job ([agent workflow](../practices/agent-workflow.md#rollback-paths)) |

## What I would change

Measure how often a low-risk change needs a revert. That number is the honest test of the rule. Run the [bug hunt](../skills/bug-hunt/SKILL.md) `cicd` checklist against every repository's risk workflow: the edit-your-own-classifier hole is easy to reintroduce when the workflow is copied to a new repository.

## Related

- Release cut policy: [case study 1](01-release-cut-policy.md)
- Proof gate: [case study 2](02-proof-gate.md)
