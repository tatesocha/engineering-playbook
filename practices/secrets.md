# Secrets

Where credentials live, how they move, how they rotate, and what to do when one leaks.

Status: approved by the owner on 24 December 2026. Date reflected: 1 December 2026.

## Where they live

| Platform | Store | Set with |
|---|---|---|
| Fly.io | Fly secrets | `flyctl secrets import` from stdin, never `flyctl secrets set KEY=value` on a command line |
| Cloudflare Workers and Pages | Worker and Pages secrets | `wrangler secret put`, or the dashboard; never `[vars]` in `wrangler.toml` |
| Supabase | Edge-function secrets; the database's own roles | `supabase secrets set` from a file that is not committed, or the dashboard |
| Modal | Modal secrets, per environment | The dashboard (the CLI takes values as arguments); code uses `modal.Secret.from_name` |
| GitHub Actions | Repository or environment secrets | Settings, or `gh secret set` from stdin |
| A developer's Mac | The macOS Keychain | Read at run time by the script that needs it |
| Mobile app (EAS) | Nothing secret: everything in the app binary is public | Publishable keys only (Supabase anon key, analytics and error-reporting keys) |

## Rules

1. **Never in code, docs, logs, artifacts, command arguments, or chat.** Arguments show up in process lists and shell history; logs and artifacts outlive the run. Pass secrets through environment variables or stdin.
2. **Least scope.** One key per purpose, scoped to one project, environment, or repository. A key that can reach a whole workspace is replaced by a narrower one when the platform offers it.
3. **Agents hold only what their task needs.** An agent never holds an approver's credential, and CI holds no personal access token.
4. **Every new error path redacts.** A test asserts the secret does not appear in the error, the log line, or the report.
5. **Publishable is not secret, and secret is never publishable.** Anything prefixed `NEXT_PUBLIC_`, `EXPO_PUBLIC_`, or `VITE_` ships to every user.

## Rotation

- Rotate on a schedule the owner sets per key (at least yearly), when someone with access leaves, and at once on any suspected leak.
- Rotate without downtime: add the new key, deploy code that accepts both, switch, then remove the old one. Keys that sign or encrypt stored data (approval signatures, sealed packages) need a rekey plan before they rotate; until it exists, they are rotated only by the owner.
- Record each rotation: which key, when, who.

## When a secret leaks

This is a SEV1 ([incidents](incidents.md)).

1. **Revoke or rotate first,** at the provider. Removing it from the repo does not un-leak it; it is in history, forks, and caches.
2. **Check use.** Read the provider's access logs for the window the key was exposed.
3. **Remove it from the source** with a normal commit. Rewrite history only if the owner decides to, and only after the key is dead.
4. **Find how it got there** and add the guard: a secret scanner in CI (gitleaks), GitHub push protection, a redaction test.

## Scanning

Secret scanning and push protection are on for every repository where GitHub offers them free (all public repositories). A pinned secret scanner (gitleaks) runs in CI for private ones.
