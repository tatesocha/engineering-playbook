# Agent workflow: code to reproof

Every step from a tracked item to a bug recreated on the fixed build and shown gone, with what runs today and what is planned. Converted from the value-chain diagram first published on 3 November 2026.

Date reflected: 3 November 2026 (public copy). Steps 8 and 9 were planned, not built, on that date.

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
| 5. Merge by risk | `risk: low` auto-merges after required checks (docs, scripts, tests); `risk: medium` (app code) merged by an agent after the sweep; `risk: high` waits for a person | [Case study 3](../case-studies/03-risk-tiered-merge.md) |
| 6. Ship and watch | App build to TestFlight, web deploy, analytics and error monitoring | Production writes need a human go-ahead; no agent deploys alone; a weekly job reports the low-risk revert rate |
| 7. Error capture | Client errors reported with name and screen only | No message, props, or user id leaves the device |
| 8. Error intake (planned) | A scheduled routine files one tracked item per error cluster | Read-only |
| 9. Real-time fix (planned) | One remote agent session per item, on its own `claude/error-fix-<item-id>` branch, draft PR; at most three at once | Migrations, edge and web deploys, and production writes run serially with a human go-ahead first; a human approves dispatch |
| 10. Reproof | The step 9 repro run again on the fixed build | Done only when both the failing and the passing proof are linked |

## The reproof loop

A fix that is merged but not reproofed is not done. If the bug is still there, step 10 sends the item back to step 9 with the new evidence. It never goes back to step 5 while the repro still fails.

## Rollback paths

- **App build:** a revert PR, with a `Reverts #<n>` line in the body, merged under the same risk rule and counted by the weekly revert-rate job.
- **Web:** the deploy script redeploys the previous commit when a post-deploy probe fails.
- **Edge function:** redeploy the previous version. Production writes still need a human go-ahead.

## Related

- [Bug lifecycle](bug-lifecycle.md): the proof record steps 2 and 10 produce.
- [Bug hunt](../skills/bug-hunt/SKILL.md): a source of tracked items at step 1.
