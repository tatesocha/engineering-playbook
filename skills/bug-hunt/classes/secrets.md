# Class: secrets

Credentials and configuration that leak: committed keys, server secrets shipped to the client, permissive CORS, and debug modes left on.

## Check

1. **Committed credentials.** Live keys in source, config, notebooks, or history. Check `git log -p -S'<prefix>'` for keys that were removed but never rotated; a removed key is still leaked.
2. **Client-bundled env.** Everything prefixed `NEXT_PUBLIC_`, `EXPO_PUBLIC_`, or `VITE_` ships to every user. The Supabase anon key is meant to be public; the service-role key, Stripe secret key, model API keys, and webhook secrets are not.
3. **Expo and mobile config.** `app.json`, `app.config.*`, and `eas.json` `extra` values are readable from the app binary.
4. **CORS.** `Access-Control-Allow-Origin: *` on an API that uses cookies or returns user data, or an origin reflected from the request with credentials allowed.
5. **Debug and error detail.** Debug mode, stack traces, or raw provider errors returned to clients.
6. **Logs and analytics.** Tokens, emails, or request bodies sent to PostHog, Sentry, or logs.

## Search starts

```bash
python3 -I "$PLAYBOOK/skills/bug-hunt/scripts/map_surface.py" . --json \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["signals"].get("secret-literal"))'   # locations only
rg -n "NEXT_PUBLIC_|EXPO_PUBLIC_|VITE_" | rg -i "secret|service|private|key|token"
rg -n -i "access-control-allow-origin|cors\(|allow_origins"
git log --all -S'sk_live_' --format='%h %ad %s' --date=short   # commits that added or removed a live Stripe key
```

## True positive looks like

`.env.example:4` holds `NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY=` and `lib/admin.ts:3` reads it on the client. Anyone who loads the site holds a key that bypasses every RLS policy.

## Common false positive

The Supabase anon key or a publishable Stripe key in the client bundle. Both are designed to be public; access control lives in RLS and server code.

## Fix and test

Rotate first, then remove. Move server secrets behind server code. Test: grep the built client bundle for the secret's variable name and prefix in CI.
