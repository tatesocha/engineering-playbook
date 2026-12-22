# Bug hunt report template

Copy this structure. Keep it to what a fixer needs; the trace is the evidence.

```markdown
# Bug hunt: <repo>

- Commit reviewed: `<full SHA>` (dirty tree: yes/no)
- Mode: full | diff since `<ref>`
- Date: YYYY-MM-DD
- Map: <files in scope> files, <SMALL|MEDIUM|LARGE>; stack: <from the map>
- Result: <n> findings (<Critical> C, <High> H, <Medium> M, <Low> L), <n> retractions

## Findings

### 1. [Severity] <Class>: <one-line statement of the defect>

- **Where:** `path/file.ts:LINE` (entry point) → `path/other.ts:LINE` → `path/sink.ts:LINE` (sink)
- **Attacker:** <who: unauthenticated / any signed-in user / tenant member / PR author>
- **Impact:** <what they walk away with, one sentence>
- **Trace:** <each hop, one line each, with the code fact that lets data through>
- **Guards checked:** <guards looked for and where they are absent or bypassed>
- **Proof:** attack: <exact request or test input> → <result> (should: <right result, usually refused or no effect>); control: <the same with only the part under test changed> → <result> (should: <right result>). Verdict: not run | proven | disproven | inconclusive (<test or live check, and when>)
- **Fix:** <smallest change, with the file and the line>
- **Test to add:** <the regression test that would fail today and pass after the fix>

## Dependency advisories

<from dep_audit.py: advisories whose vulnerable code is not shown reachable, one line each with the fix version.
An advisory with a reachable path is a finding above instead.>

## Retractions

### <candidate>
- **Signal:** <what looked like a bug, file:line>
- **Killed by:** gate question <n>: <evidence, with the guard's file:line>
- **Why it looked real:** <one line>

## Coverage

- Read in full: <entry points, shards, classes>
- Read by signal only: <areas>
- Not read: <areas and why: generated, vendored, out of scope, time>
- Classes with no candidates: <list>
- Passes: <n> (first, then blind); candidates found by the first pass only, the blind pass only, and both; stopped by <two passes with no new High or Critical | spend cap | SMALL repo, one pass>
- Dismissal review: <fresh session | same session (SMALL)>; <n> upheld, <n> narrowed, <n> overturned, <n> unresolved

## Next run

`map_surface.py <repo> --since <this SHA>`
```

## Writing rules

- Lead each finding with the defect, not the method. "Any signed-in user can read any project" beats "IDOR found in projects API".
- Use "can", not "could potentially". If it is not proven, the severity already says so.
- One finding per root cause. Ten endpoints missing the same owner check are one finding with ten locations.
- No secret values, tokens, personal data, or customer names in the report, including in quoted code.
- The report lives outside the target repo (`~/.bug-hunt/<repo>/`). If it must be shared, share it privately; a finding is a working exploit description until it is fixed.
