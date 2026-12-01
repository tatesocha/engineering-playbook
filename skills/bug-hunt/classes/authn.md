# Class: authn

Authentication: proving who the caller is. Findings here are usually account takeover.

## Check

1. **Token verification.** JWTs are verified for signature, algorithm (pinned, never `none`), expiry, issuer, and audience. `jwt.decode` without verify, `verify=False`, `ignoreExpiration`, or reading claims before verifying are findings.
2. **Supabase sessions on the server.** Use `auth.getUser()` (verifies with the auth server) for authorization decisions, not `getSession()` alone, which trusts the cookie.
3. **Password reset and magic links.** Tokens are single-use, expire, are bound to the account, and the redirect target is on an allow-list. A reset link built from the request's `Host` header is host-header poisoning.
4. **OAuth.** `state` is generated and checked; `redirect_uri` is exact-match; the provider account is linked by verified email or provider id, not by an unverified email claim.
5. **OTP and codes.** Six digits or fewer need attempt limits and expiry. Compare in constant time.
6. **Sessions.** Cookies carrying sessions are `HttpOnly`, `Secure`, `SameSite=Lax` or stricter. Session rotates on sign-in and privilege change. Sign-out invalidates server-side where there is server state.
7. **Account linking and email change.** Changing email or adding a sign-in method requires re-auth or confirmation on the old address.

## Search starts

```bash
rg -n "jwt\.decode|verify\s*=\s*False|ignoreExpiration|algorithms" -g '*.py' -g '*.ts' -g '*.js'
rg -n "getSession\(|getUser\(" -g '*.ts' -g '*.tsx'
rg -n -i "reset|magic|otp|verify_code|redirect_to|redirectTo|emailRedirectTo"
rg -n "headers\.get\(['\"]host|request\.host|X-Forwarded-Host" -i
```

## True positive looks like

`lib/auth.ts:22` calls `supabase.auth.getSession()` in a route handler and trusts `session.user.id` to authorize a write. A forged or stale cookie passes.

## Common false positive

`getSession()` used only to decide which UI to render, with every data call protected by RLS. No authorization rests on it.

## Fix and test

Verify on the server with `getUser()` or full JWT verification. Test: send a request with an expired or tampered token, assert 401.
