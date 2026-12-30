# First 30-day public evidence baseline

Date reflected: 30 December 2026.

This is an initial observational baseline, not a claim that the practices caused better outcomes. It covers the **public engineering-playbook repository** only. The product teams described in the case studies are different populations. Their internal metrics and source records are intentionally not published.

## Observed public repository activity

**Window:** 30 complete Pacific-time days, 30 November 00:00 through 30 December 00:00, 2026 (end exclusive). GitHub UTC interval: 2026-11-30T08:00:00Z ≤ merged_at < 2026-12-30T08:00:00Z. Read on 30 December; no account or author identifiers collected in the tables.

| Measure | Observed | Interpretation |
|---|---:|---|
| Merged pull requests | 20/20 retrieved | All distinct merged PR records returned by the complete query, not production releases |
| Median PR creation-to-merge elapsed | 393.5 seconds (6m 34s) | Lead time, including any review and wait; not active verification time |
| PRs with explicit conventional reversal title/body markers | 0/20 | Metadata screen only, not actual rollback or semantic reversal rate |
| Main-reachable commit records with conventional revert-message markers | 0/25 | Separate commit-ancestry population at the pinned main; not a second PR count |

### Anonymized weekly bins

The final bin has two days. Each row uses the same created-to-merged elapsed definition.

| Pacific dates, inclusive | Merged PRs | Median elapsed seconds |
|---|---:|---:|
| Nov 30–Dec 6 | 2 | 3,151 |
| Dec 7–13 | 4 | 4,392 |
| Dec 14–20 | 0 | Not applicable |
| Dec 21–27 | 11 | 189 |
| Dec 28–29 | 3 | 476 |
| **Total** | **20** | **393.5 (across individual PRs, not bin medians)** |

The observed range was 9–850,628 seconds. A 9-second merge is not evidence of a 9-second verification run. Changing mix, review before a PR opens, and outliers limit interpretation.

### Anonymized individual elapsed observations

The row keys below are arbitrary, sorted by bin and elapsed seconds, not actual PR IDs or identities. The bin number refers to the preceding weekly table; there is no row-level author, project, or private source data.

| Row | Bin | Elapsed seconds |
|---|---:|---:|
| C01 | 1 | 268 |
| C02 | 1 | 6034 |
| C03 | 2 | 544 |
| C04 | 2 | 572 |
| C05 | 2 | 8212 |
| C06 | 2 | 850628 |
| C07 | 4 | 45 |
| C08 | 4 | 54 |
| C09 | 4 | 90 |
| C10 | 4 | 117 |
| C11 | 4 | 118 |
| C12 | 4 | 189 |
| C13 | 4 | 249 |
| C14 | 4 | 381 |
| C15 | 4 | 406 |
| C16 | 4 | 748 |
| C17 | 4 | 915 |
| C18 | 5 | 9 |
| C19 | 5 | 476 |
| C20 | 5 | 8379 |

### Direct proof examples

- [PR 28](https://github.com/tatesocha/engineering-playbook/pull/28) reports 73 scoped local tests on each of two runtimes. The independently read [hosted pull-request run](https://github.com/tatesocha/engineering-playbook/actions/runs/52189044669) was completed and successful. The hosted run is a verified run-status observation, not proof of device or production outcomes.
- [PR 26](https://github.com/tatesocha/engineering-playbook/pull/26) records a fail-first link-checker regression, generated cases and mutation checks. This is reported in public PR proof; not independently rerun for this baseline.

### What this baseline cannot answer

| Desired outcome | Status | Why |
|---|---|---|
| Reversion rate for autonomous changes | Unavailable | No complete independent classification of autonomous vs human-authorized merge, mature observation window or semantic revert linkage |
| Escaped production defects | Unavailable | This documentation/tooling repo is not a product release ledger |
| CI cost saved | Unavailable | Runner runtime is not a billed charge; no reconciled before/after billing records |
| Incomplete handoffs caught | Unavailable | No complete linked handoff-attempt denominator and frozen gate result ledger |
| Verification duration | Unavailable | PR timestamps are not start and independent end of verification |
| Effect of the policy on quality, time or cost | Unavailable | No comparable before/after cohort |

Zero conventional markers does not establish zero reverts, defects or rollbacks. An unobserved outcome is not zero.

## Reproducibility

- Public source: [pinned main e888e6e](https://github.com/tatesocha/engineering-playbook/commit/e888e6edb74345370586c5aa2d475262e29ce297).
- Query [GitHub merged PR search](https://github.com/tatesocha/engineering-playbook/pulls?q=is%3Apr+is%3Amerged+merged%3A2026-11-30T08%3A00%3A00Z..2026-12-30T07%3A59%3A59Z). API search uses `repo:tatesocha/engineering-playbook is:pr is:merged merged:2026-11-30T08:00:00Z..2026-12-30T07:59:59Z`, 100 results per page, all pages; total_count=20, incomplete_results=false, 20 unique returned. Reconcile each merge timestamp to the half-open interval. PR elapsed = merged_at − created_at, median over all 20 valid durations; weekly bins use the merge timestamp. Independent retrieval reconciled the same total and median.
- Commit ancestry: GitHub commits for the pinned main, since=2026-11-30T08:00:00Z, until=2026-12-30T07:59:59Z; 25 distinct returned, subsequent page empty. This is main-reachable ancestry, not first-parent-only history. Screen commit subjects beginning with “Revert” or the conventional “This reverts commit” marker; PR metadata likewise screened explicit reversal terms in title and conventional linked reversal statements in body. Broader keyword matches were reviewed as policy, local deliberate controls or other product changes, not confirmed reversals. Do not treat the screen as semantic analysis.
- The public query is mutable if hosting metadata changes. The census above records the observed count, window and source revision. Update only with a new dated observation; never silently overwrite this baseline.

## Prospective outcome measurement contract

Use the existing [verification receipt](../../templates/verification-receipt.json), [checkpoint ledger](../../templates/checkpoint-ledger.json), [bug lifecycle](../../practices/bug-lifecycle.md), release records and actual billing export. Do not introduce a competing task ledger. Freeze the population, evidence source, observation window, acceptance threshold and exclusions before measuring, with a distinct reviewer. Keep row identities private; publish aggregate approved results and missingness only.

| Measure | Numerator or statistic | Denominator / eligibility |
|---|---|---|
| Autonomous merge reversal | Original autonomous changes with a confirmed linked reversal | All independently classified eligible autonomous merges with a full predeclared 14-day follow-up; report immature, unknown-origin and missing-link counts separately |
| Escaped defects | Deduplicated confirmed defects attributable to a shipped revision | All mature shipped releases in scope; report defects and affected-release ratio separately |
| CI expense | Actual billed runner/tool charges, including retries and cancellations | Comparable release/workload cohort; reconcile billing by run; calculate difference only with comparable baseline |
| Incomplete handoffs caught | Unique eligible handoffs whose frozen proof gate detected missing/invalid evidence before acceptance | All audited eligible handoffs, including holds; show unaudited population |
| Verification time | Elapsed from first required check start to independent acceptance, including retries and review waits | All eligible completed verification attempts; report p50/p90, open and unavailable separately |

Track baseline and candidate cohorts separately by approved risk tier, merge authorization mode and scope. Review material failures and incomplete evidence rather than tuning a threshold to make the result green. Start with independent review and an authorized separate merger; opt into limited author-initiated merges only after organization-specific evidence and approval. Do not grant new permissions from this document.

No raw customer data, private repository identifiers, source code, secrets, or internal metrics enter this public record. If the owner approves a future sanitized product-level aggregate, record its approved scope and independently verified source; otherwise leave that measure unavailable.
