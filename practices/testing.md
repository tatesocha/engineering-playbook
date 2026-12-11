# Testing

The bar a change must clear before it is handed back, and which tests each kind of change needs.

Status: draft for the owner's review. Date reflected: 1 December 2026. Property tests for fixed bugs and test data in production added 11 December 2026.

## Every change

1. **Type check and the full test suite run locally,** and the result is quoted with counts and skips.
2. **Never skip, disable, weaken, quarantine, or delete a test to get green.** Say which test fails and why.
3. **Required checks are green on the current head** before merge.

## By kind of change

| Change | Required test |
|---|---|
| Bug fix | A test that fails before the fix and passes after it, on the same commit ([bug lifecycle](bug-lifecycle.md)). The PR names it. |
| Bug fix in a parser, validator, or formatter, or in code that handles money, dates, units, or counters | Also a property test over generated inputs (Hypothesis for Python, fast-check for TypeScript) that states the invariant the bug broke, with the failing input pinned as an explicit example so it runs every time |
| New behaviour | Unit tests for the logic, and one test at the boundary the user or caller touches (route, function, screen) |
| Auth, permissions, RLS | A test per role: the allowed caller succeeds, another user and an anonymous caller are refused |
| Money, credits, limits | A concurrency test: N parallel requests against a balance of one, exactly one succeeds |
| Webhooks | An unsigned request is refused with no state change; a replayed signed event is a no-op |
| Migrations | Forward (and down, where it exists) on a throwaway copy; the read-back query |
| New error path | The error says what failed in words already approved, and a redaction test shows no secret in it |
| Screen | A simulator walk (Tier 1) or device walk (Tier 2), recorded per row; anything a simulator cannot exercise is listed as cannot be simmed |

## End-to-end

- Web: Playwright against a preview deploy for the flows that make money or sign people in.
- iOS: Maestro flows on EAS for sign-in and the core flow, run before each cut.
- An end-to-end suite that is still a pilot is reported as a pilot, not as coverage.

## Checks that test the checks

- A guard script or CI check has a test that shows it still catches what it is for (feed it the bad case, assert it fails).
- Where logic is critical (approvals, money, signatures), mutation testing: every mutant must be killed by an assertion, not by a crash.
- Flaky tests are fixed or deleted with the owner's yes, never retried until green. A concurrency test runs several times in CI.

## Test data in production

Tests and walks that write to production (a test signup, a sandbox purchase, a seeded account) mark their rows at write time: a `test` flag or tag set by the test, not inferred later from an email pattern. Every count, dashboard, and "last real signup" figure excludes marked rows. Unmarked test rows make a quiet week look busy, and the owner plans from that number.

## Coverage

No coverage percentage target. Coverage is reviewed by risk: every path on the bug hunt's ranked list (other users' data, money, production writes, code execution) has a test.
