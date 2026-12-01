# Class: concurrency

Races and non-idempotent state changes: two requests interleave, or one request is retried, and money, credits, or limits move twice.

## Check

1. **Read-then-write.** Code that reads a balance, quota, seat count, or "already redeemed" flag, decides in application code, then writes. Two concurrent requests both pass the check. The fix is a single conditional write (`update ... set credits = credits - 1 where id = :id and credits >= 1 returning *`), a transaction with row locks, or a unique constraint.
2. **Idempotency keys.** Payment, fulfilment, invite, and email-sending endpoints accept and enforce an idempotency key, or derive one from the object id.
3. **Retries.** Queue workers, cron jobs, and webhook handlers can run the same job twice. Each side effect checks a durable record first, atomically.
4. **TOCTOU on files and permissions.** A permission checked, then the object fetched again by id for the action. Check and act on the same row.
5. **Client-trusted ordering.** Sequence numbers, timestamps, or "version" fields supplied by the client.

## Search starts

```bash
rg -n -i "balance|credits|quota|seats|redeem|coupon|inventory|limit" -g '*.ts' -g '*.py' -g '*.sql'
rg -n -i "idempotency|idempotent|unique|on conflict|for update"
rg -n "\.upsert\(|UPDATE .* SET" 
```

## True positive looks like

`lib/credits.ts:18` selects `credits`, checks `credits > 0` in JavaScript, then updates `credits = credits - 1`. Twenty parallel requests spend one credit twenty times.

## Common false positive

The check and the write are one SQL statement, or the write is guarded by a unique constraint the code relies on. Cite the statement or the constraint.

## Fix and test

Make the check part of the write, or add the constraint. Test: fire N parallel requests at a balance of 1; assert exactly one succeeds.
