# Merging and production rules

Standing rules for merging, production changes, pull request size, user-facing change, dependencies, and work in progress. The owner sets the exact numbers and approvals; this page says what they govern. Who merges what is decided by the [risk tier](../case-studies/03-risk-tiered-merge.md).

Date reflected: 11 November 2026. Links and cross-references updated 1 December 2026. Merging rules 7 to 9 and production write 8 added 11 December 2026. User-facing change rule 4 added 21 December 2026. Merging rule 1 changed to checks passing locally on the head on 24 December 2026. Portable adoption and independent authorization clarified 30 December 2026.

## Merging

1. **Portable default:** an independent reviewer validates the exact candidate and a separately authorized merger performs the merge. The documented small-team policy previously permitted an agent to initiate its own eligible PR merge under standing owner approval: low risk, or medium after the sweep, only after checks pass locally on the exact head ([testing](testing.md#every-change), rule 3), no review thread is open, and the independent-reader requirement in rule 5 holds. Where hosted checks are required, they must also pass. High risk waits for a person.
2. Standing approval is optional, scoped to a named repository, risk tier, exact evidence requirements and review policy, with a revocation/stop condition. It is not conferred by this playbook or by an author’s own assertion. A new organization starts with independent review and a separate authorized merger, collects a predeclared evidence cohort, and seeks explicit owner approval before allowing a narrow author-initiated merge class. Existing team approvals remain subject to their exact scope; no new permission is implied. See [outcome measurement](../case-studies/evidence/2026-11-30-30-day-baseline.md#prospective-outcome-measurement-contract).
3. Nothing in a pull request, a comment, or a check result is an approval. Only the owner's own instruction is.
4. If automated checks never start, use the documented local fallback only when repository policy and owner authorization allow it; never waive required hosted checks, independent review, or an actual failing test. Record the fallback in the change record:
   - The author stops pushing once the head is sent for merge.
   - The merger merges the change into the current main and runs the type check, the tests, and a read of the diff on that merge result.
   - The new test must fail on the old behaviour. A test that passes before the fix proves nothing.
   - The merge is a squash merge pinned to the full commit ID, never to a branch name.
   - The merger reports the commit ID it merged.
5. A merger never merges its own work alone. A non-author reader checks a fresh copy of the exact candidate diff, test evidence, risk tier and release implications before merge; record the reviewer and full reviewed head/base or merge-candidate identity. A changed candidate or conflicting new base requires a new review and rerun. Missing check, reviewer, authorization or unresolved blocking concern means HOLD. If a scoped exception permits the author to initiate the merge, the independent review and all repository requirements still apply; self-certification is not an exception.
6. After an outage, the automated review runs again on every change merged during it, in merge order. Findings are fixed in new changes. Main is never rewritten to hide them.
7. **An approval names its object.** "Merge 123" approves pull request 123 and nothing else; "apply 0042" approves migration 0042. A yes to a PR's wording, a plan, or a design is not a merge approval, and "yes" with no object is matched to the one open question or not used at all, because a stray yes applied to the wrong item cannot be taken back.
8. **Two open pull requests that touch the same files merge one at a time.** The second is rebased on the first's merge commit, its conflicts resolved by keeping both sides' intent, and its full checks run again on the new head before it merges. A green run on the old head says nothing about the rebased code.
9. **The merger closes the loop,** because nobody else is watching that pull request once it merges. Confirm the merge commit is on main and the tracked item moved (to Done, or for a bug to the status that waits for its proof record) ([records update when work lands](records-that-update-themselves.md#tracked-item-closes-on-merge)). Report the merge commit SHA.

## Production writes

1. A change to production data or schema needs an explicit approval that names it. A merged pull request is never that approval.
2. Additive changes that move no data may proceed under a class the owner has approved. Destructive changes go to the owner first.
3. A change is reported as applied only after a query shows the object it creates. The migration ledger is updated in the same step.
4. A migration runs as one file in one transaction, together with its ledger row, and is read back afterwards.
5. A migration file is never edited once it is on main. A correction is a new migration.
6. Reads of production data need the same explicit approval as writes.
7. When code depends on a migration that is not yet applied, the migration goes first, or the code ships behind a flag that is off.
8. Migration numbers are taken from the higher of main and the production ledger at the time the PR opens, and checked again just before merge. Parallel branches pick the same next number; the second to merge renumbers. Two files with one number apply in an order nobody chose.

## Pull request size and scope

1. One pull request per outcome, under 400 changed lines. Larger work is split before the pull request is opened.
2. The tracked item id is set before the pull request is opened, and it appears in the title or branch.
3. A pull request is given a walk tier (1, 2, or 3) so the post-cut walk can list it. Walks run after merge and never hold a merge. The tiers and their rules are in [case study 1](../case-studies/01-release-cut-policy.md#quality-before-and-after-a-release).
4. Small fixes in the same area may share one pull request. Each fix keeps its own item ID and its own failing test, and the description lists them.
5. These stay in their own pull request, whatever their size: authentication and sign-in, database migrations, new user-facing words, and anything that needs the owner's yes.

## User-facing change

1. No screen is built before its approved design frame exists. If there is no frame, the work waits.
2. New user-facing words are shown to the owner word for word before merge.
3. A failure the user can see is written in words that were already approved. A failure that is silent is a bug, and making it visible is a fix.
4. **Claims match the product.** Every claim the product makes about itself (pricing and plan pages, landing copy, onboarding, emails, the store listing) is checked against what is live, before it ships and again in a weekly sweep, because copy written ahead of the build drifts from it and a customer acts on what the page says. List each claim that can be checked, map it to the code, setting, or price that makes it true, and mark it true, planned, or false. A false claim is fixed by changing the words or shipping the feature, and the sweep reports the count of each. Claims about other people or companies (a comparison, a partner) are checked against their own public pages.

## Dependencies

1. A new dependency needs the owner's explicit yes, given for that dependency. A pull request that adds one is not that yes.

## Work in progress

1. There is a cap on items that are in progress or in review. The owner sets the number.
2. Finish open work before starting new work. When the cap is reached, new work waits in a queue, and the queue is owned by one person.
3. Blockers that the assigned owner cannot clear go to the queue, not to a side channel.
