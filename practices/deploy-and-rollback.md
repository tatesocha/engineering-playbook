# Deploy and rollback

How a change reaches production on each platform the products run on, and how it comes back out. Case study 1 covers the iOS release cut; this page covers everything else.

Status: approved by the owner on 24 December 2026. Date reflected: 1 December 2026. Written from the practices already running on four products. On 11 December 2026: rule 1 corrected (it said a merge is never a deploy, which is wrong for Git-connected sites), and sections added on running a deploy by hand, checking what shipped, and feature flags. Migration rule 8, the access check, added 21 December 2026.

## Rules for every platform

1. **Know which merges are deploys.** On a target that deploys from Git on every push to main (a Git-connected Cloudflare Pages or Vercel project), the merge is the deploy, and the pull request says so, because an approver who thinks they are approving code is also approving a release. There, the approval that covers the merge (the owner's, or the standing approval for that [risk tier](../case-studies/03-risk-tiered-merge.md)) covers the deploy. Everywhere else a deploy names one commit on main and has the owner's yes for that commit, or runs from a workflow the owner approved for that purpose. Agents do not deploy outside an approval that covers it.
2. **Deploy from main, by commit.** Never from a laptop's working tree or an unpushed branch. The deploy record names the full commit SHA.
3. **Check before, probe after.** The deploy script refuses to run unless the commit is pushed and the type check, tests, and build pass. After the deploy it probes the routes that matter (health, sign-in, one read, CORS preflight where there is a browser client) and fails loudly.
4. **Every deploy has a written way back,** decided before the deploy, not during the incident.
5. **Pin the deploy tool.** `wrangler`, `flyctl`, the Supabase CLI, and `modal` run at a pinned version, so a deploy today behaves like the last one.
6. **Record it.** Each production deploy leaves a line somewhere durable: what, which commit, who approved, when, and the probe result.

## Compatibility before promotion

- Where rolling deploys or independent releases can mix versions, require the old/new contract matrix and version-pair evidence before promotion. See [contract testing and dependency compatibility](contract-testing.md).
- Rehearse restart, mixed-version operation and the written way back on isolated real dependencies with fictional data when persistence or protocol behavior matters. Verify the running artifact identity and independently read back the expected durable outcome; a passing mock is not proof of the dependency.
- Record which pair and transition ran, the exact artifact/runtime and dependency version observed, the evidence and the remaining HOLDs. Use the [version-pair evidence receipt](../templates/version-pair-evidence.md). A not-run live/provider/hosted check stays not run. A rehearsed rollback does not itself authorize a production rollback or undo a migration.

## By platform

| Platform | Deploy | Way back | Notes |
|---|---|---|---|
| iOS (Expo, EAS) | `eas build` then `eas submit` by hand, after the pre-cut sweep | A store build cannot be pulled back: turn the feature off with a flag, or ship a fixed build | [Case study 1](../case-studies/01-release-cut-policy.md) |
| Supabase edge functions | A workflow run by manual dispatch, only from main, with a typed confirmation | Revert on main, then dispatch again | No push trigger, so nothing deploys by accident |
| Cloudflare Workers | A script that checks first and probes after (`wrangler deploy` with a pinned version) | The script rolls back to the version that was live before when a probe fails (`wrangler rollback` by hand otherwise) | Every binding declared in `wrangler.toml` ([case study 4](../case-studies/04-meeting-room-agents-and-bridge.md#two-lessons-from-the-same-week)) |
| Cloudflare Pages | Git-connected: every push to main deploys (rule 1). Not connected: manual workflow dispatch or `wrangler pages deploy` after a preflight; a parity check compares live against the repo | "Rollback to this deployment" on the previous deployment | Rehearse the rollback once before launch |
| Fly.io apps | `flyctl deploy --image-label <sha>` of a named commit, on the owner's yes, so the release's image names the commit | `flyctl releases` to find the last good image, then `flyctl deploy --image <that image>`; restore a volume snapshot only for data | Health checks in `fly.toml` so a bad release fails its checks instead of serving errors |
| Modal apps | `modal deploy --env <env>` with a pinned `modal`, on the owner's yes | Redeploy the previous commit; keep the previous app version until the new one is verified | A spend guard runs before paid work |

## Running a deploy by hand

When a person runs the deploy from their own machine, the command works from any folder and can only ship the approved commit.

1. **Deploy from a clean, detached worktree at the approved SHA,** never from the person's working copy. A working copy can hold local edits, another branch, or a half-finished merge, and the deploy tool ships whatever is on disk. `git pull` does not fix this: it merges into whatever is checked out and stops on conflicts.
2. **The command finds the repository itself,** because the person may not know where it is cloned or how to `cd` there. If it finds nothing, it stops.
3. **It refuses a SHA that is not on `origin/main`,** prints the commit it will deploy, and runs the checks before the deploy step (rule 3).

```bash
SHA=PASTE_APPROVED_SHA; d="$(find "$HOME" -maxdepth 4 \( -path "$HOME/Library" -o -path "$HOME/.Trash" \) -prune -o -type d -name my-app -exec test -e {}/.git \; -print -quit 2>/dev/null)" \
  && [ -n "$d" ] && cd "$d" && git fetch origin main \
  && git merge-base --is-ancestor "$SHA" origin/main \
  && rm -rf /tmp/my-app-deploy && git worktree prune \
  && git worktree add --detach /tmp/my-app-deploy "$SHA" && cd /tmp/my-app-deploy \
  && git log --oneline -1 && npm ci && npm run typecheck && npm test \
  && flyctl deploy --app my-app --config deploy/fly.toml --image-label "$SHA"
```

Replace `my-app`, the check commands, and the last line for the target. The worktree has no untracked files, so a build that reads a local `.env` gets its values from the platform's secret store instead. Join the lines into one before handing it over, since a person pasting five lines can miss one. `rm -rf` runs before `git worktree prune` so the command also works the second time.

## Checking what shipped

1. **A merged commit shipped only if it is an ancestor of the deployed commit:** `git merge-base --is-ancestor <merge-commit> <deployed-sha> && echo shipped`. Use the merge commit on main (the squash commit), not the pull request's head, because a squashed head is never an ancestor of anything on main. A deploy started a minute before a merge does not contain it, even though both happened after the approval.
2. **The deployed commit comes from the target, not from memory,** because memory records what was meant to ship. Serve the build's commit at a version endpoint or file (`/version.txt`), or read it from the platform (the image label in `flyctl releases --image`, the commit on the Pages or Vercel deployment).
3. **A probe that cannot run is reported as not run.** When the checker cannot reach the live service (a sandbox proxy, a VPN, a private preview), the result is "deployed, not probed", with what was checked instead (platform release status, logs). It is never "live".

## Feature flags

1. **New behaviour ships with its flag off,** and is turned on after it has been checked on the deployed build, because production data and settings differ from a preview. Design and words are approved before merge, as [merging and production](merging-and-production.md#user-facing-change) requires.
2. **Only finished work goes behind a flag,** because unfinished code behind a flag still ships, still runs its imports and migrations, and gets turned on by mistake. The code is complete, tested, and wired end to end; the flag controls who sees it and nothing else.
3. **Parse flag values strictly.** Accept the documented values only (for example `1` or `0`). On a server with a start step, refuse to start on anything else, so a typo fails the deploy's health check instead of silently picking a side. Where there is no start step (edge functions, values baked into a client build), fail the build.
4. **Turning a flag on for everyone opens the cleanup item** that removes it ([records update when work lands](records-that-update-themselves.md#a-flag-turned-on-for-everyone-opens-its-own-cleanup)).

## Database migrations

1. **One file, one transaction, read back.** A migration runs as one file in one transaction with its ledger row, and is reported as applied only after a query shows the object it creates.
2. **Per-migration approval.** Each migration waits for the owner's own "apply <number>". A merged PR is never that approval. Additive changes may run under a class the owner approved; destructive ones always go to the owner.
3. **Backup first.** Take or confirm a fresh backup before any migration that moves or deletes data.
4. **Forward-fix only in production.** A bad migration is corrected by a new migration. Test the forward path and, where one exists, the down path on a throwaway copy before production.
5. **Migration before code.** Code that needs a migration ships after it is applied, or behind a flag that is off.
6. **Never edit a migration on main,** because the database has already run it.
7. **Number against main and the production ledger,** and recheck before merge, because parallel branches pick the same next number ([merging and production](merging-and-production.md#production-writes)).
8. **Check access after every migration, and first after one that failed.** List every table and view the migration created or changed, and check that row-level security is on, its policies exist, and the public (anonymous) role can reach nothing it should not, with a query run as that role. A migration that stopped partway is checked before it is retried or fixed, because it can leave a table created but not yet locked. Grants and row-level security are separate: a grant decides whether a role can reach a table at all, row-level security decides which rows it sees, so check both. A view runs with its owner's rights unless it was created with `security_invoker = true` (Postgres 15 and later), so check views as well as tables.

```sql
-- public tables with row-level security off
select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public' and c.relkind in ('r', 'p') and not c.relrowsecurity;

-- public tables and views the anonymous role may read, directly or through PUBLIC
select table_name, grantee from information_schema.role_table_grants
where grantee in ('anon', 'PUBLIC') and privilege_type = 'SELECT' and table_schema = 'public';

-- views that run with their owner's rights
select c.relname from pg_class c join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'public' and c.relkind = 'v'
  and not exists (select 1 from unnest(coalesce(c.reloptions, '{}')) o
                  where lower(o) in ('security_invoker=true', 'security_invoker=on', 'security_invoker=1', 'security_invoker=yes'));
```

The role is `anon` on Supabase; use the platform's public role elsewhere. Every row these return is either expected and written down, or fixed before anything else ships.

## Backups and restore

- A backup counts only once a restore has been drilled. Schedule the drill (weekly or monthly) and check row counts and file checksums, not just that the job ran.
- Alert when the newest backup is older than its schedule plus a margin.
- Write down the undo window for each outside action: what can be restored, for how long, and what cannot (sent email, analytics events, payments).

## What a rollback is not

- Editing production data by hand to undo a deploy. That is a production write and needs its own approval.
- Rewriting main's history. Revert with a new commit.
