# Class: errors

Error handling that fails open or leaks: an exception skips a check, a default grants access, or an error message tells the attacker what they need.

## Check

1. **Fail-open.** A `try` wrapping an auth, signature, ownership, or payment check whose `catch` continues to the protected action. A missing config value treated as "no restriction". A feature flag that defaults to on when the flag service is down.
2. **Swallowed errors.** `catch {}`, `except: pass`, `.catch(() => null)` on a write that the caller then reports as done. The user is told something happened that did not.
3. **Defaults.** `role = user.role || "admin"`, `allowed = config.get("allow", True)`, permissive defaults on missing env.
4. **Error leaks.** Stack traces, SQL errors, provider error bodies, or internal hostnames returned to clients. Report only when the leaked detail enables something (a secret, an internal URL, a user enumeration that matters).
5. **Partial failure.** Multi-step operations without a transaction or compensation leave records half-written (charged but not provisioned, account created without its tenant row).

## Search starts

```bash
rg -n "catch\s*\([^)]*\)\s*\{\s*\}|except\s*:\s*pass|except Exception:\s*pass|\.catch\(\(\)\s*=>"
rg -n "\|\|\s*['\"]admin|\?\?\s*true|get\([^)]*,\s*True\)"
rg -n -i "stack|traceback|err\.message|str\(e\)" -g '*route*' -g '*api*' -g '*handler*'
```

## True positive looks like

`lib/guard.ts:30` wraps `verifyToken(req)` in `try { ... } catch { /* token service down */ }` and then calls `next()`. When the token service errors, every request is let through.

## Common false positive

A swallowed error in best-effort telemetry or cache warming, where nothing downstream depends on the result.

## Fix and test

Fail closed: deny on error, and surface the failure in words the user was already shown. Test: make the dependency throw; assert the request is refused and no state changed.
