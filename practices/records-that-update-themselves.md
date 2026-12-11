# Records that update themselves

When work lands, the records about it change in the same step: the tracked item closes, the release notes gain a line, the owner's queue loses an ask, the migration ledger gains a row. A record that waits for someone to remember it drifts, and people act on what it says.

Date reflected: 11 December 2026. Written from the Desk and Volley work of 10 December 2026, where merged work was found still marked In Review.

## The rule

Every event that finishes something (a merge, a deploy, an applied migration, a shipped build, a flag turned on for everyone) runs code that updates every record that depends on it. A person checks the result. Updating by hand is the fallback, because the hand step is the one that gets skipped.

Each mechanism below names its trigger, what it writes, and the check that proves it ran.

## Tracked item closes on merge

| | |
|---|---|
| Trigger | The pull request merges to the default branch. |
| Mechanism | The PR description carries a closing keyword and the item id, for example `Fixes DESK-713`. Linear moves the item to the status set for "On PR or commit merge" in each team's own workflow settings ([Linear: GitHub](https://linear.app/docs/github)). GitHub's own issues close the same way ([GitHub docs](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)). |
| Check | After merge, the merger reads the item's status. If it is not Done, the merger moves it and says the automation did not fire. |

Details that decide whether it works:

1. **The automation is per team.** A team whose merge rule is unset leaves items in In Review forever, and nothing errors. Check the setting once per team; a new team starts without it.
2. **The keyword goes in the description,** not only in a commit message. Commit-message linking needs an extra toggle and webhook in Linear's GitHub settings.
3. **A PR that does part of an item uses a non-closing word** (`Part of DESK-713`, `Refs DESK-713`). It links without closing. An item with several closing PRs moves only when the last one merges.
4. **One PR, several items:** one closing line per item (`Fixes ON-12`, `Fixes ON-19`).
5. **A nightly reconcile job** lists items still in review or in progress whose linked PRs are all merged, and either moves them or reports them. This catches missed webhooks and teams with the rule unset.

## Release notes from closed items

| | |
|---|---|
| Trigger | A build is cut (TestFlight, a store release) or a web deploy runs. |
| Mechanism | A script takes the commit range since the last shipped build, extracts the item ids from the merged PRs in that range, reads each item's title from the tracker, and writes the notes. For TestFlight the notes go into the build's "What to Test" text through the App Store Connect API (`betaBuildLocalizations`, field `whatsNew`) ([Apple](https://developer.apple.com/documentation/appstoreconnectapi/beta-build-localizations)). |
| Check | The notes list the same item ids as the commit range. A PR in the range with no item id is listed under "no tracked item", never dropped. |

Build the notes from the commit range. A list of "items closed this week" includes items closed on branches that have not shipped. Linear's release pipelines do the range-to-items step for you on Business and Enterprise plans ([Linear: Releases](https://linear.app/docs/releases)); the script above does it on any plan.

## Feedback to item to fix to reply

| | |
|---|---|
| Trigger | A tester or user leaves feedback (a TestFlight comment, a support message). |
| Mechanism | A scheduled job reads new feedback (for TestFlight: the App Store Connect API's beta feedback screenshot and crash submissions ([Apple](https://developer.apple.com/documentation/appstoreconnectapi/beta-feedback-screenshot-submissions))) and files one tracked item per report, with the feedback id in the item. The fix PR says `Fixes <id>`. When the build that contains the fix ships, the job drafts a reply to the person who reported it. |
| Check | Every feedback id maps to exactly one item. The job stores the last feedback id it read, so a re-run files nothing twice. |

The job drafts the reply and the owner sends it, because a message to a real person goes out on the owner's yes.

## The owner's queue clears itself

| | |
|---|---|
| Trigger | The thing an ask was waiting for becomes true. |
| Mechanism | Every ask in the owner's queue carries a check that returns true once the ask is done: a query, an API read, a setting lookup. The job that posts the queue runs every check first and drops the asks whose check passes. |
| Check | An ask with no check is refused when it is added, because nobody can tell when it is done. |

Examples of checks: the PR is merged (`gh api repos/{owner}/{repo}/pulls/{n} --jq .merged`); the secret exists (`flyctl secrets list`); the migration's object exists (a `select` against the catalog); the deploy is live (the version endpoint returns the expected commit).

## Migrations mark themselves applied

| | |
|---|---|
| Trigger | A migration is applied to production. |
| Mechanism | The apply script runs the file and its ledger row in one transaction, reads back the object it creates, and only then closes the migration's tracked item and updates the status page. The item id is an argument to the script, so the link is made where the work happens. |
| Check | A comparison job lists every migration file in the repo against the production ledger. A file on main with no ledger row, or a ledger row with no file, is reported. |

Applying still needs the owner's "apply <number>" ([deploy and rollback](deploy-and-rollback.md#database-migrations)). The script records the apply after the owner approves it.

## Deploys record themselves

| | |
|---|---|
| Trigger | A production deploy finishes its probes. |
| Mechanism | The deploy script writes one record (commit SHA, who approved, time, probe result) and comments on every tracked item whose id appears in the commits between the previously deployed SHA and this one. |
| Check | `git merge-base --is-ancestor <merged-sha> <deployed-sha>` is true for every item the record claims shipped. |

## A flag turned on for everyone opens its own cleanup

| | |
|---|---|
| Trigger | A flag's default changes to on for all users. |
| Mechanism | Each flag is registered with an owner and a removal date. The script or PR that flips it to on-for-all files a tracked item to delete the flag and its dead branch. A CI check fails once an on-for-all flag passes its removal date. |
| Check | The flag registry and the code agree: no flag in code that is missing from the registry, and the reverse. |

## What stays manual

- Any message to a person outside the team.
- Applying a migration, deploying, and turning a flag on. The records update after these; the decisions stay with the owner.
- Closing an item whose fix is merged but not proven. The [bug lifecycle](bug-lifecycle.md) closes a bug on its proof record, so for bugs the merge rule moves the item to a "merged" status, and the proof closes it.

## Related

- [Labels and triage](labels-and-triage.md): where the item id comes from.
- [Merging and production rules](merging-and-production.md): who merges and who approves.
- [Deploy and rollback](deploy-and-rollback.md): the deploy and migration steps these records follow.
