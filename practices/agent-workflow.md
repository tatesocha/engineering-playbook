# Agent workflow: code to reproof

Every step from a tracked item to a bug recreated on the fixed build and shown gone, with what runs today and what is planned. Converted from the value-chain diagram first published on 3 November 2026.

Date reflected: 3 November 2026 (public copy). Steps 8 and 9 were planned, not built, on that date. Sections on the owner's queue, checking results, and scheduled runs added 11 December 2026. No idle agents added 21 December 2026. Step 5's merge bar changed to checks passing locally on 24 December 2026.

## The chain

```mermaid
flowchart TD
  S1[1 Code inception] --> S2[2 Build and open the PR]
  S2 --> S3[3 Verify]
  S3 --> S4[4 Validate]
  S4 --> S5[5 Merge by risk]
  S5 --> S6[6 Ship and watch]
  S6 --> S7[7 Error capture]
  S7 -.-> S8[8 Error intake into the tracker: planned]
  S8 -.-> S9[9 Real-time fix, named owner: planned]
  S9 --> S10[10 Reproof]
  S10 -->|bug still there| S9
  S10 -->|repro passes on fixed build| DONE[Done: failing and passing proof linked]
```

| Step | What happens | Gate |
|---|---|---|
| 1. Code inception | Tracked item with one named owner | Premise verified against code or data before routing |
| 2. Build and open the PR | Draft PR with the tracked id in the title and a type line | Labels set from the body; risk tier set by a workflow; for bug work, the repro shown failing before the fix |
| 3. Verify | Type check, every guard script, required CI checks, automatic review | Review threads answered and resolved |
| 4. Validate | Simulator walk; design parity against the approved frame | Anything the simulator cannot exercise is marked cannot be simmed and goes to a device |
| 5. Merge by risk | The historical team flow: eligible low risk after exact-head local checks, medium after the sweep, high waits for a person; independent review, required hosted checks and explicit scoped authorization still apply. Separate authorized merger is the portable default | [Case study 3](../case-studies/03-risk-tiered-merge.md) |
| 6. Ship and watch | App build to TestFlight, web deploy, analytics and error monitoring | Production writes need a human go-ahead; no agent deploys alone; a weekly job reports the low-risk revert rate |
| 7. Error capture | Client errors reported with name and screen only | No message, props, or user id leaves the device |
| 8. Error intake (planned) | A scheduled routine files one tracked item per error cluster | Read-only |
| 9. Real-time fix (planned) | One remote agent session per item, on its own `claude/error-fix-<item-id>` branch, draft PR; at most three at once | Migrations, edge and web deploys, and production writes run serially with a human go-ahead first; a human approves dispatch |
| 10. Reproof | The step 9 repro run again on the fixed build | Done only when failing original and passing fixed proof, both exact source/build identities and comparable repro conditions are linked |

## The reproof loop

A fix that is merged but not reproofed is not done. If the bug is still there, step 10 sends the item back to step 9 with the new evidence. It never goes back to step 5 while the repro still fails.

## Rollback paths

- **App build:** a revert PR, with a `Reverts #<n>` line in the body, merged under the same risk rule and counted by the weekly revert-rate job.
- **Web:** the deploy script redeploys the previous commit when a post-deploy probe fails.
- **Edge function:** redeploy the previous version. Production writes still need a human go-ahead.

## The owner's queue

Agents run many threads at once, and an ask left inside one thread gets lost. Every ask that waits on the owner goes into one numbered list, most urgent first.

1. **One list, re-posted whenever it changes.** Never an ask that lives only in a thread.
2. **Each line is ready to act on:** the exact words to reply with ("Merge 123", "apply 0042"), a direct link to where the owner acts, and, for a command, the full command that finds its own folder ([running a deploy by hand](deploy-and-rollback.md#running-a-deploy-by-hand)).
3. **Each line has a check that clears it** ([records update when work lands](records-that-update-themselves.md#the-owners-queue-clears-itself)).
4. **Only real decisions,** because every question costs the owner a context switch. When the owner can reverse a choice in a word, the agent makes it and says what it chose. When the owner already answered in another thread, the agent looks the answer up.
5. **Commands are tried before they are handed over:** a dry run (`wrangler deploy --dry-run`, a migration on a scratch copy) or a run on a copy, so the owner is not the first to find a typo. Commands an agent may not run in production are still tried this way.

## Checking results

The agent checks its own work against the system that holds the truth: query the database, read the deploy's version endpoint, read the logs, call the API. It does not ask the owner for a screenshot or to "check it worked". When the agent cannot reach the system, it says what it could not check and who can, and the claim stays at the stage it reached.

## Scheduled runs

A routine that runs on a timer (a watch, a nightly reconcile, a sweep) records every run, including runs that found nothing.

1. Each run writes one line: time, what it read, counts, and whether it posted.
2. A run that did not happen (usage limit, crash, the host was down) is reported as missing on the next run. A gap in the log is never read as "nothing new".
3. A watch has an end date and a final summary written from the recorded runs, then pauses itself, because a watch nobody reads keeps spending.

## No idle agents

A finished or blocked thread that waits for someone to notice it spends hours doing nothing while ready work sits in the queue.

1. **A thread that finishes its item starts the next ready item** from the [scored backlog](labels-and-triage.md#scored-backlog) in the same turn, and says which one.
2. **A blocked thread moves on.** It puts its ask in the owner's queue, names what it is blocked on, and starts its next ready item.
3. **Every thread keeps a few ready items queued** (the owner sets how many), so finishing one never means waiting for the next to be planned.
4. **The roll call looks for idle threads, not only crashed ones.** A thread with nothing in progress while ready items are queued is started on the next one, the same as a dropped session is restarted.
5. **Every report ends with three lines:** on now, next, blocked.

## Portable checkpoints and handoffs

A thread changing tools, hosts or agents writes a checkpoint to the item's authoritative private record before moving on. A checkpoint names the work ID, accountable owner, exact source revision, hash of the evidence/input manifest, evidence references, state, next step, blocker, creation and expiry. Keep one ordered ledger; append a successor linked to the previous ID, never overwrite a prior decision. Recheck the authoritative latest ledger, work owner and source/input identity before resuming. A stale, changed, ambiguous, blocked or completed checkpoint does not dispatch work. Recheck blockers at the truth source; do not invent progress. A handoff is context, never permission: re-read the current approval rule, and obtain any approval required for the exact intended action and current source. Old approvals cannot follow a changed source or scope. Example: a planned deploy at commit A cannot authorize commit B. For multiple agents, the tracker assigns one accountable owner per item and transfers that owner explicitly; a ledger does not claim a lock or release it.

## Related

- [Bug lifecycle](bug-lifecycle.md): the proof record steps 2 and 10 produce.
- [Bug hunt](../skills/bug-hunt/SKILL.md): a source of tracked items at step 1.
- [Agent harness](agent-harness.md): models, review, spend limits, and tracing around each step.
