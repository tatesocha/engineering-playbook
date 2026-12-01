# Class: webhooks

Inbound webhooks and payment state: anyone can POST to a webhook URL, so the handler must prove the sender, refuse replays, and change state exactly once.

## Check

1. **Signature.** Verified on the raw request body, before parsing, with the provider's library (`stripe.webhooks.constructEvent`, GitHub `X-Hub-Signature-256` with HMAC and constant-time compare). A handler that parses JSON first and verifies a re-serialised body fails on valid events or skips verification.
2. **Secret source.** The signing secret comes from server env, not code, and is not shared across environments.
3. **Replay.** Timestamp tolerance enforced; event ids recorded so a replayed event is a no-op.
4. **Idempotency.** Provider retries are normal. Fulfilment, credit grants, and emails keyed on the event or object id, with a unique constraint, not a read-then-write check.
5. **Trusting the payload.** Amount, plan, and customer come from the verified event or a fresh provider API read, never from client-supplied metadata alone.
6. **Fail closed.** A verification error returns 400 and changes nothing. A `try` around verification that falls through to processing is a bypass.

## Search starts

```bash
rg -n -i "webhook" -g '*.ts' -g '*.js' -g '*.py'
rg -n "constructEvent|construct_event|X-Hub-Signature|hmac|timingSafeEqual|compare_digest"
rg -n "req\.json\(\)|request\.json\(\)|await request\.text\(\)" -g '*webhook*'
```

## True positive looks like

`app/api/stripe/route.ts:12` reads `await req.json()`, checks `event.type === "checkout.session.completed"`, and grants credits. There is no signature check. Anyone can POST a fake event and grant themselves credits.

## Common false positive

Verification happens in a shared wrapper or middleware that the map did not flag. Find and cite it.

## Fix and test

Verify the raw body with the provider library; store processed event ids under a unique constraint. Test: POST an unsigned event and assert 400 with no state change; POST the same signed event twice and assert one grant.
