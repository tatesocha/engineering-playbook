<!-- Proof gate: tick each line, or write why it cannot be ticked. -->

Tracked item: <!-- id; never TBD. The id is also in the branch name. -->
**Type:** <!-- bug | feature | chore -->
**Walk tier:** <!-- 1 visible change or shared flow | 2 needs a device | 3 copy, backend, flag-off or docs -->

## Standard
<!-- One line, written before starting: what done looks like. -->

## Why
<!-- The premise this rests on, and how it was checked (a query, a read, a run). Quote it. -->

## What changes

## How it was checked
<!-- What ran, with counts and result. For a fix: the test that failed before and passes after, on the same commit. -->

## Still unverified
<!-- What was not run or cannot run here (device, real account, purchase, push), and who can run it. Never listed as passed. -->

## Proof gate
- [ ] Standard written before starting; premise verified and quoted.
- [ ] One outcome, under 400 changed lines (or the reason it could not be split).
- [ ] Full test suite and type check run locally: counts, skips, result.
- [ ] Required checks green on the current head, or the failure named with a link.
- [ ] Nothing skipped, disabled, weakened, or deleted to get green.
- [ ] No new dependency, secret, migration, production write, or user-facing words without the owner's yes, named here.
- [ ] Risk label left to the pipeline.
