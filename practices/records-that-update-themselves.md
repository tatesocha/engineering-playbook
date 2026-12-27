# Records update when work lands

When work lands, the records about it change in the same step: the tracked item closes, the release notes gain a line, the owner's queue loses an ask, the migration ledger gains a row. A record that waits for someone to remember it drifts, and people act on what it says.

Date reflected: 11 December 2026. Deploy tags, the merged-not-deployed query, and the flag rule's safety-control exception added the same day.

## The rule

Every event that finishes something (a merge, a deploy, an applied migration, a shipped build, a flag turned on for everyone) runs code that updates every record that depends on it, and a person checks the result. Updating by hand is the fallback, because the hand step is the one that gets skipped.

Each mechanism below names its trigger, what it writes, and the check that proves it ran.

## Tracked item closes on merge

| | |
|---|---|
| Trigger | The pull request merges to the default branch. |
| Mechanism | The pull request description carries a closing keyword and the item id, for example `Fixes ABC-123`. Linear moves the item to the status set for "On PR or commit merge" in each team's own workflow settings ([Linear: GitHub](https://linear.app/docs/github)). GitHub's own issues close the same way ([GitHub docs](https://docs.github.com/en/issues/tracking-your-work-with-issues/using-issues/linking-a-pull-request-to-an-issue)). |
| Check | After merge, the merger reads the item's status. If it is not Done, the merger moves it and says the automation did not fire. |

Set up and check these once per tracker:

1. **The automation is per team.** A team whose merge rule is unset leaves items in In Review forever, and nothing errors. Check the setting once per team; a new team starts without it.
2. **The keyword goes in the description,** not only in a commit message. Commit-message linking needs an extra toggle and webhook in Linear's GitHub settings.
3. **A pull request that does part of an item uses a non-closing word** (`Part of ABC-123`, `Refs ABC-123`) and keeps the id out of its title and branch name. Linear links a pull request from its title and branch as well as its description, and a title or branch link moves the item on merge by default. An item with several closing pull requests moves only when the last one merges.
4. **One pull request, several items:** one closing line per item (`Fixes ABC-12`, `Fixes ABC-19`).
5. **Bug fixes close on proof, not on merge** ([bug lifecycle](bug-lifecycle.md#close)). A bug-fix pull request uses `Part of <id>` so the merge links without closing, and the step that attaches the proof record closes the item.
6. **A nightly reconcile job** lists items still in review or in progress whose linked pull requests are all merged, moves the non-bug items to Done, and posts the list of what it moved and which bugs still lack proof. This catches missed webhooks and teams with the rule unset.

## Release notes from closed items

| | |
|---|---|
| Trigger | A build is cut (TestFlight, a store release) or a web deploy runs. |
| Mechanism | A script takes the commit range since the last shipped build, extracts the item ids from the merged pull requests in that range, reads each item's title from the tracker, and writes the notes. For a web deploy the notes go into the deploy record. For TestFlight they go into the build's "What to Test" text through the App Store Connect API (`betaBuildLocalizations`, field `whatsNew`) ([Apple](https://developer.apple.com/documentation/appstoreconnectapi/beta-build-localizations)). |
| Check | The notes list the same item ids as the commit range. A pull request in the range with no item id is listed under "no tracked item", never dropped. |

Build the notes from the commit range. A list of "items closed this week" includes items closed on branches that have not shipped. Linear's release pipelines do the range-to-items step for you on Business and Enterprise plans ([Linear: Releases](https://linear.app/docs/releases)); the script above does it on any plan.

## Feedback to item to fix to reply

| | |
|---|---|
| Trigger | A tester or user leaves feedback (a TestFlight comment, a support message). |
| Mechanism | A scheduled job reads new feedback (for TestFlight: the App Store Connect API's beta feedback screenshot and crash submissions ([Apple](https://developer.apple.com/documentation/appstoreconnectapi/beta-feedback-screenshot-submissions))) and files one tracked item per report, with the feedback id in the item. The fix pull request names the item as the sections above describe. When the build that contains the fix ships, the job drafts a reply to the person who reported it. |
| Check | Every feedback id maps to exactly one item. The job stores the last feedback id it read, so a re-run files nothing twice. |

The job drafts the reply and the owner sends it, because a message to a real person goes out on the owner's yes.

## The owner's queue clears itself

| | |
|---|---|
| Trigger | The thing an ask was waiting for becomes true. |
| Mechanism | Every ask in the owner's queue carries a check that returns true once the ask is done: a query, an API read, a setting lookup. The job that posts the queue runs every check first and drops the asks whose check passes. |
| Check | An ask is added with its check. For a pure decision (pick a name, choose an option) the check is that the owner's answer is recorded. An ask with no check of either kind is refused, because nobody can tell when it is done. |

Examples of checks: a deploy is owed while `git log preview-deployed..origin/main` returns commits; the PR is merged (`gh api repos/OWNER/REPO/pulls/NUMBER --jq .merged`); the secret exists (`flyctl secrets list`); the migration's object exists (a `select` against the catalog); the deploy is live (the version endpoint returns the expected commit).

## Migrations mark themselves applied

| | |
|---|---|
| Trigger | A migration is applied to production. |
| Mechanism | The apply script runs the file and its ledger row in one transaction, reads back the object it creates, and only then closes the migration's tracked item. The item id is an argument to the script, so the link is made where the work happens. |
| Check | A comparison job lists every migration file in the repo against the production ledger. A file on main with no ledger row, or a ledger row with no file, is reported. |

Applying still needs the owner's "apply <number>" ([deploy and rollback](deploy-and-rollback.md#database-migrations)). The script records the apply after the owner approves it.

## Deploys record themselves

| | |
|---|---|
| Trigger | A production deploy finishes its probes. |
| Mechanism | The deploy runs from a clean worktree at the approved commit on main ([running a deploy by hand](deploy-and-rollback.md#running-a-deploy-by-hand)). It prints notes from the commits since the last deploy tag, deploys, and probes. Only when the probes pass does it write the record into the repository: an annotated tag named for the environment and time (`preview-2026-12-11T023612Z`) whose message holds the notes, the probe result, the image, and who approved, then it moves a pointer tag (`preview-deployed`) to the same commit and pushes both. It also comments on every tracked item whose id appears in those commits. A failed deploy or probe writes no tag, so the tags only ever mark commits that passed. |
| Check | `git merge-base --is-ancestor <merge-commit> preview-deployed` is true for every item the record claims shipped, using the merge commit on main ([checking what shipped](deploy-and-rollback.md#checking-what-shipped)). |

```bash
TAG="preview-$(date -u +%Y-%m-%dT%H%M%SZ)" \
  && git tag -a "$TAG" -F deploy-notes.txt "$SHA" \
  && git tag -f preview-deployed "$SHA" \
  && git push origin "$TAG" && git push -f origin preview-deployed
```

The pointer tag is force-moved by design; the dated tags never move, so the history of what ran where stays in the repository. Tag names are per environment (`preview-`, `prod-`), because one pointer for two environments says nothing about either.

### Merged but not deployed

What is merged and not yet live is a query, not something anyone remembers:

```bash
git fetch origin main --tags --force && git log --oneline preview-deployed..origin/main
```

An empty result means everything merged is live on that environment. The owner's queue carries a "deploy owed" line only while this query returns commits, and drops it on its own once a deploy moves the pointer tag.

## A flag turned on for everyone opens its own cleanup

| | |
|---|---|
| Trigger | A flag's default changes to on for all users. |
| Mechanism | Each flag is registered with an owner and a removal date, because a flag with no owner never gets removed. The script or pull request that flips it to on-for-all files a tracked item to delete the flag and its dead branch, and writes that item's id into the flag's registry row. A flag kept on purpose as a safety control (a kill switch for a paid provider, a maintenance mode) records that reason in the row instead. CI fails any on-for-all flag whose row has neither, and any whose removal date has passed. |
| Check | The flag registry and the code agree: no flag in code that is missing from the registry, and the reverse. |

## What stays manual

- Any message to a person outside the team, because it speaks for the business.
- The decision to apply a migration, deploy, or turn a flag on. That decision belongs to the owner, or to a standing approval the owner gave for that class of change ([merging and production](merging-and-production.md#production-writes), [deploy and rollback](deploy-and-rollback.md#rules-for-every-platform)). The records update after it.

## Transfer and supersession checks

Trigger: owner handoff, material evidence/source revision change, explicit blocker resolution, or expiry. Mechanism: append a new linked checkpoint and update the current record's authoritative pointer/digest in the same tracked step. Do not rewrite or silently replace the old row. Check: read current tracker owner and latest ledger pointer, compare source/evidence identities, confirm old record cannot be reused, and publish only the hold reason or context-only result. An expired or superseded row remains history. If the authoritative pointer cannot be verified, fail HOLD. A checkpoint cannot mark a bug Done, approve a merge, send a message or authorize a deploy; those gates remain separate.

## Related

- [Labels and triage](labels-and-triage.md): where the item id comes from.
- [Merging and production rules](merging-and-production.md): who merges and who approves.
- [Deploy and rollback](deploy-and-rollback.md): the deploy and migration steps these records follow.
