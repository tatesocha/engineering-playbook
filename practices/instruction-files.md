# Instruction files for agents

How to write the standing instruction file an agent reads at the start of every session (`CLAUDE.md` in Claude Code, `AGENTS.md` for Codex and most other agents), and what belongs in a hook, a permission rule, or a skill instead.

Date reflected: 11 November 2026. Enforcement section added 1 December 2026. Merging example changed to checks passing locally on 24 December 2026.

## Why it exists

A session starts with no memory of earlier ones. Without a file, every session guesses how you merge, what "done" means, and which commands prove a change works, and two sessions guess differently. The file is the one place a decision is written once and applied every time.

## Pick the right mechanism

Prose guides; configuration enforces. Put each rule in the strongest place that can hold it.

| Mechanism | Holds | Strength |
|---|---|---|
| Hook (for example a `PreToolUse` hook in `.claude/settings.json`) | A rule a script can check: block a push to `main`, block edits to applied migrations, run the type check before a commit | Enforced every time |
| Permission rule (`allow`/`deny` in settings) | Which exact commands and targets an agent may run alone | Enforced; see the narrow deploy rule in [case study 4](../case-studies/04-meeting-room-agents-and-bridge.md#two-lessons-from-the-same-week) |
| CI check | A rule about the result: tests pass, links resolve, risk label set | Enforced at merge |
| Skill | A multi-step procedure loaded only when the task needs it (a review, a release cut) | Followed when loaded |
| Instruction file | Standing rules, definitions, and pointers to the above | Followed most of the time |

A rule that keeps being broken in prose belongs one row up. Figma reported that moving a class of guidance from an agents file into hooks cut that class of bug by about half ([source](https://figma.com/blog/how-figma-stays-ahead-of-vulnerabilities-with-agents)).

## What goes in the file

Only what an agent would otherwise get wrong:

1. **How to check the work.** The exact commands that must pass before a change is handed back, and what to quote from their output.
2. **Standing rules.** What the agent may do alone and what needs the owner's yes (a production write, a new dependency, new user-facing words).
3. **What "done" means.** The stages work moves through and which one the agent may claim.
4. **Things that have bitten you.** Each with the reason on the same line. A rule with a reason gets applied to cases you did not foresee.
5. **Shorthand.** The team's names for labels, tiers, and environments.
6. **What not to touch.** Generated files, applied migrations, files owned by another team or tool.

## What stays out

- **Secrets.** Point to where they are kept.
- **What the code already says.** A second copy drifts.
- **History.** Decisions and their dates belong in a decision record or a case study.
- **Essays.** Put the rule in one line and link the explanation.

## How to write rules that get followed

- Make each rule checkable. "Run `npm run typecheck` before every commit" can be verified; "be careful with the database" cannot.
- Put the reason on the same line: "Never edit a migration once it is on main, because the database has already run it."
- Start with the ten lines that would have saved the last three sessions. Add a line when a session gets something wrong, not before.
- Date the rules that change.
- Ask the agent to restate the rules after an edit. A gap shows up in the restatement.
- One file per repository at the root. Add a file in a subfolder only when that part has rules that would confuse the rest.
- When a tool reads `AGENTS.md` and Claude Code reads `CLAUDE.md`, keep one source and point the other at it, so they cannot drift.

## Example

```markdown
# Instructions for this repository

## Before handing back any change
- Run `npm run typecheck && npm test`. Quote the pass and fail counts.
- Never skip or disable a test to get green. Say which test fails and why.

## Merging
- risk: low needs exact-head checks, an independent reader and authorized merger. A scoped standing approval is optional; do not infer one from this example.
- Anything that touches the database schema waits for the owner's typed approval.

## Done means
- Built: the code is written and the checks pass.
- Verified: the walk on a device has been run and passed.
- Shipped: merged and deployed.
- Accepted: the owner has seen it working.
- Claim only the stage you have reached, because a check can pass on code that does not do the thing.
```

## Related

- The human version of the same rules: [merging and production rules](merging-and-production.md).
- The questions you answer while writing the file: [interview before building](interview-before-building.md).
