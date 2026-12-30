<!-- Proof gate: tick each line, or write why it cannot be ticked. -->

Fixes <!-- item id, e.g. ABC-123; never TBD. The id is also in the branch name. For a bug fix or a partial change write "Part of ABC-123" and keep the id out of the title and branch. -->
**Type:** <!-- bug | feature | chore -->
**Walk tier:** <!-- 1 visible change or shared flow | 2 needs a device | 3 copy, backend, flag-off or docs -->

## Standard
<!-- One line, written before starting: what done looks like. -->

## Why
<!-- The premise this rests on, and how it was checked (a query, a read, a run). Quote it. -->

## What changes

## How it was checked
<!-- What ran, with counts and result. For a fix: the identical test failing on the original revision/build and passing on the fixed revision/build, full source SHAs and applicable artifact identities for both, comparable inputs/procedure/environment except the intended fix, and the property test that pins the failing input. -->

## Still unverified
<!-- What was not run or cannot run here (device, real account, purchase, push), and who can run it. Never listed as passed. -->

## Proof gate
- [ ] Standard written before starting; premise verified and quoted.
- [ ] One outcome, under 400 changed lines (or the reason it could not be split).
- [ ] Full test suite and type check run locally: counts, skips, result.
- [ ] That local run is on the head commit, with its SHA quoted; a hosted CI result is quoted too when one ran on that commit.
- [ ] Nothing skipped, disabled, weakened, or deleted to get green.
- [ ] A bug fix adds a property test with the failing input pinned, or says why no input can be generated.
- [ ] No new dependency, secret, migration, production write, or user-facing words without the owner's yes, named here.
- [ ] Risk label left to the pipeline; independent non-author reviewer and reviewed head/base or merge-candidate identity recorded; authorized merger/standing scope and required checks confirmed.
- [ ] After merge: the tracked item moved (Done, or for a bug the status that waits for proof); moved by hand and noted if the automation did not fire.
