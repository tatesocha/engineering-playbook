# Deploy and rollback

How a change reaches production on each platform the products run on, and how it comes back out. Case study 1 covers the iOS release cut; this page covers everything else.

Status: draft for the owner's review. Date reflected: 1 December 2026. Written from the practices already running in Volley, Onbrand, The Desk, and Portwell.

## Rules for every platform

1. **A merge is never a deploy.** A deploy names one commit on main and has the owner's yes for that commit, or runs from a workflow the owner approved for that purpose. Agents do not deploy on their own.
2. **Deploy from main, by commit.** Never from a laptop's working tree or an unpushed branch. The deploy record names the full commit SHA.
3. **Check before, probe after.** The deploy script refuses to run unless the commit is pushed and the type check, tests, and build pass. After the deploy it probes the routes that matter (health, sign-in, one read, CORS preflight where there is a browser client) and fails loudly.
4. **Every deploy has a written way back,** decided before the deploy, not during the incident.
5. **Pin the deploy tool.** `wrangler`, `flyctl`, the Supabase CLI, and `modal` run at a pinned version, so a deploy today behaves like the last one.
6. **Record it.** Each production deploy leaves a line somewhere durable: what, which commit, who approved, when, and the probe result.

## By platform

| Platform | Deploy | Way back | Notes |
|---|---|---|---|
| iOS (Expo, EAS) | `eas build` then `eas submit` by hand, after the pre-cut sweep | A store build cannot be pulled back: turn the feature off with a flag, or ship a fixed build | [Case study 1](../case-studies/01-release-cut-policy.md) |
| Supabase edge functions | A workflow run by manual dispatch, only from main, with a typed confirmation | Revert on main, then dispatch again | No push trigger, so nothing deploys by accident |
| Cloudflare Workers | A script that checks first and probes after (`wrangler deploy` with a pinned version) | The script rolls back to the version that was live before when a probe fails (`wrangler rollback` by hand otherwise) | Every binding declared in `wrangler.toml` ([case study 4](../case-studies/04-meeting-room-agents-and-bridge.md#two-lessons-from-the-same-week)) |
| Cloudflare Pages | Manual workflow dispatch or `wrangler pages deploy` after a preflight; a parity check compares live against the repo | "Rollback to this deployment" on the previous deployment | Rehearse the rollback once before launch |
| Fly.io apps | `flyctl deploy` of a named commit, on the owner's yes | `flyctl releases` to find the last good image, then `flyctl deploy --image <that image>`; restore a volume snapshot only for data | Health checks in `fly.toml` so a bad release fails its checks instead of serving errors |
| Modal apps | `modal deploy --env <env>` with a pinned `modal`, on the owner's yes | Redeploy the previous commit; keep the previous app version until the new one is verified | A spend guard runs before paid work |

## Database migrations

1. **One file, one transaction, read back.** A migration runs as one file in one transaction with its ledger row, and is reported as applied only after a query shows the object it creates.
2. **Per-migration approval.** Each migration waits for the owner's own "apply <number>". A merged PR is never that approval. Additive changes may run under a class the owner approved; destructive ones always go to the owner.
3. **Backup first.** Take or confirm a fresh backup before any migration that moves or deletes data.
4. **Forward-fix only in production.** A bad migration is corrected by a new migration. Test the forward path and, where one exists, the down path on a throwaway copy before production.
5. **Migration before code.** Code that needs a migration ships after it is applied, or behind a flag that is off.
6. **Never edit a migration on main,** because the database has already run it.

## Backups and restore

- A backup counts only once a restore has been drilled. Schedule the drill (weekly or monthly) and check row counts and file checksums, not just that the job ran.
- Alert when the newest backup is older than its schedule plus a margin.
- Write down the undo window for each outside action: what can be restored, for how long, and what cannot (sent email, analytics events, payments).

## What a rollback is not

- Editing production data by hand to undo a deploy. That is a production write and needs its own approval.
- Rewriting main's history. Revert with a new commit.
