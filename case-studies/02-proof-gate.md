# Case study 2: A proof gate for work handed between people and agents

**Date reflected:** 2 November 2026. The pull request checklist's checks line changed to a local run on 24 December 2026.
**Context:** Volley. Work is done by a mix of people and AI agents. Each agent has a role and an owner. Results come back to a single decision maker.

## Problem

Work kept coming back half-finished, or the same question was asked twice. The team already had a roster of owners and a set of tools, but nothing checked whether a piece of work was actually done before it was handed back.

## Policy

Before any agent hands work to the decision maker or posts a result, it ticks the checklist for that kind of work. The result carries the ticked list. If a line cannot be ticked, the reason is written next to it.

The gate applies the same way to every work type:

1. **Standard first.** Before starting, write one line: what done looks like.
2. **Verify the premise.** Check the claim the work rests on with a query, a read, or a run. Quote what was checked.
3. **Links, always.** Every pull request, task, document, and page named is a link.
4. **Ledger.** Report counts by state.
5. **Never re-ask.** If the decision maker already picked an option, pass the pick on. Do not ask again.

Checklists exist for a pull request, a design frame, a task item, a device or ops step, a document, and a decision request. Each has its own short list.

## Example checklist: pull request

- [ ] Task ID in the title and body, or a reason there is none.
- [ ] Risk label set by the pipeline, not by the author.
- [ ] Assignee and reviewer set.
- [ ] "How it was checked" names what ran, and what is still unverified.
- [ ] Premise verified and quoted in "Why".
- [ ] Checks pass locally on the head commit, with the result quoted ([testing](../practices/testing.md#every-change), rule 3).
- [ ] Nothing skipped, disabled, or quarantined to get green.

## Flow

```mermaid
flowchart LR
  W[Work starts] --> S[Write the standard]
  S --> V[Verify the premise]
  V --> D[Do the work]
  D --> C{Checklist for this work type ticked?}
  C -->|no, reason written| D
  C -->|yes| L[Hand back with ledger counts]
  L --> A[Sweep checks handoffs against the list]
```

A scheduled sweep compares open handoffs against the checklist and flags any handoff that skipped it. The flags go to the coordinating agent.

## Trade-offs

- Checklists add a few minutes to each handoff. The team judged that cheaper than a second round of questions.
- A checklist can be ticked falsely. The sweep and the quoted evidence are the check against that, not the tick itself.

## Measures

Counted from the sweep reports, never estimated. Case-specific product outcome counts remain unavailable; the [30-day public playbook baseline](evidence/2026-11-30-30-day-baseline.md) reports a separate measured population and a prospective outcome collection method. It does not establish this case study’s effectiveness.

| Measure | Source |
|---|---|
| Handoffs flagged by the sweep, by week | Sweep reports |
| Repeat questions to the decision maker | Decision queue |

## What I would change

Keep the checklists short. A long checklist gets skipped. Start with the three work types that cause the most rework, and add more only when a gap shows up.

## Related

- Release cut policy: [case study 1](01-release-cut-policy.md)
- Risk-tiered merging: [case study 3](03-risk-tiered-merge.md)
