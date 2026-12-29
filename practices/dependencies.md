# Dependencies

How packages and paid services are added, kept current, and checked.

Status: approved by the owner on 24 December 2026. Date reflected: 1 December 2026. Paid services section added 11 December 2026.

## Adding one

1. **The owner's yes, for that package.** A pull request that adds a dependency is not the yes. The request names the package, the exact version, its licence, why the standard library or an existing dependency will not do, and a clean advisory check.
2. **Exact pins and a lockfile.** `package-lock.json`, `pnpm-lock.yaml`, `uv.lock`, or a hash-locked `requirements.lock`. CI installs from the lockfile only (`npm ci`, `uv sync --locked`, `pip install --require-hashes`) and fails when the lockfile is out of date.
3. **Lock-file changes are high risk** under the [risk tiers](../case-studies/03-risk-tiered-merge.md), so they never auto-merge.
4. **Install hooks are a review item.** A new package with a `preinstall` or `postinstall` script is read before it is approved.

## Keeping current

- Dependabot version updates weekly, one grouped PR per ecosystem for minor and patch, majors on their own. [Template](../templates/dependabot.yml). Free on GitHub.
- Dependabot security updates on, so a fix for a known advisory opens a PR without waiting for the weekly run.
- GitHub Actions pinned to a full commit SHA, with the version in a comment; Dependabot keeps the SHAs current.
- Tools that deploy (`wrangler`, `flyctl`, Supabase CLI, `modal`) pinned, and bumped on purpose with a test deploy to a preview.

## Checking for advisories

- In CI on every pull request: `npm audit --omit=dev` or the [bug hunt's](../skills/bug-hunt/SKILL.md) `dep_audit.py`, and `pip-audit` for Python. Fail on a critical or high advisory in a direct dependency; list the rest.
- In every [bug hunt](../skills/bug-hunt/SKILL.md): an advisory becomes a finding only when the vulnerable function is reachable.
- Code scanning (CodeQL) where GitHub offers it free (public repositories, or private ones on a plan that includes it).

## Paid services

1. **Free first.** A paid service or plan is chosen only when the free option loses a capability or quality the work needs, because a small monthly cost per service adds up across four products. The choice is flagged to the owner with its monthly cost.
2. **A cap at the provider before first use,** because an in-app cap does not stop a leaked key or a loop that bypasses the app. Use a hard spend limit where the provider has one. Where it only offers a budget alert, set the alert and add a circuit breaker in the app that stops paid calls when the day's spend passes its limit.
3. **An in-app cap per user or per day as well,** checked before the paid call, not after. The provider cap is the backstop; the in-app cap is what users meet.
4. **Know the cost of one run.** Each paid operation (one model call path, one render, one GPU job) has a measured cost per run written next to its cap, so a price or plan change can be checked against it.

For cross-system operational imports, handoff, provenance and bounded tool comparisons, use the [operational data workflow practice](operational-data-workflow.md) alongside this existing gate. Date reflected: 28 December 2026.
