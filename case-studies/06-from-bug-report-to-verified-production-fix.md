# From bug report to verified production fix

Date reflected: 30 December 2026.

**Case: source merged, but a public research portal still served older reports.**

A site build and check passed. A revised publication was on main. A reader still opened the old edition. The corrective work was not another code change: it was establishing which artifact was actually published, performing the missing release step, and independently reading the result back.

This is a real, anonymized **owner-reported** production publication issue, not a verified paying-customer complaint. It concerns a public static site, not an application database, payment path or live integration. Internal source identifiers and evidence links are retained in the team's private release record. No customer or financial impact is inferred.

## 1. The report

The product owner opened one of the published PDFs and found the earlier text-heavy version rather than the approved redesign. A screenshot showed the old document; the expectation was the approved edition at the existing public URL. The source change had already been merged.

**Standard:** the existing public links must serve the exact approved publication artifacts, not merely a successful build or a merged revision.

## 2. The investigation

The agent separated three facts that had been conflated:

| Layer | What the record established |
|---|---|
| Source | The reviewed publication change was merged to main. |
| Build and check | A site-only build/check completed successfully. |
| Production | The owner's screenshot still showed the earlier edition. A check-only command explicitly reported that nothing had been sent out. |

The observed mismatch was enough to hold the release status. There was no need to guess whether caching, the browser, or the hosting provider was at fault.

## 3. The failing reproduction

Open the existing report link on the public site and compare the observed PDF edition with the approved candidate. The owner's pre-release screenshot showed the earlier document; the build/check command reported success but explicitly no publication. That combination disproved “source merged means revised report live.”

The original observed edition was documented by the report and screenshot, not independently captured as a full before-byte hash. Do not upgrade it into a byte-exact pre-release reproduction.

This was a **release-state discrepancy**, not a confirmed code defect. It therefore did not justify inventing a new code change or a property-test failure.

## 4. The proposed correction

Keep the already reviewed source intact. Use the exact merged candidate and the existing approved site-only deployment process. Verify that the scope is the public site, not the operational application or its integrations.

After publication, retrieve the actual public files and routes independently. Compare artifact bytes with the approved release manifest; inspect the rendered publication collection. Preserve the existing access behavior of a separate legacy document whose source was not recovered.

## 5. The independent review

Before release, a separate review checked preservation of source content and evidence artifacts, the local site build and scoped web tests. A release check did not itself publish anything; it was not counted as a successful deployment.

The candidate's source revision and artifact identities were pinned in the private release record. The observed earlier PDF screenshot and post-publication artifact readbacks are distinct receipts. The review did not establish hosted CI, real-device behavior, or any application/provider outcome.

## 6. The merge and release decision

The owner had merged the approved editorial change. The missing publication was handled separately using the normal site-only release route under the owner's authorization. A merge was not treated as authorization for an application deploy, or as proof the public site changed.

No second source change was needed for this correction. The status remained unresolved until public readback succeeded.

## 7. Production verification

In the dated 30 December production receipt, a separate reader fetched the live public artifacts from their actual links and compared them against the approved output. The checked publication sample was:

| Observed scope | Exact matches or observations |
|---|---:|
| Approved PDFs | 7/7, containing 195 pages |
| Reproducibility downloads | 4/4 |
| Visual assets checked | 66/66 |
| Page routes checked | 8/8 normalized HTML routes |

The desktop browser showed the revised collection. This dated receipt proves the public publication surface in the checked scope; it did not prove all responsive/device paths, overall accessibility, the app deployment, or customer use. The release issue stayed in review for the outstanding checks.

## 8. Outcome and recurrence prevention

The live public URLs served the revised reports. The verified site artifacts matched the approved release. The team retained the exact approved manifest and live readback; subsequent reconciliation keeps source merge, site release and application deployment as separate states.

The corrective change was successful for this observed release. Sustained recurrence has not been measured over a predeclared later observation window. No adoption, conversion, revenue, customer-satisfaction or financial claim is made.

## 9. Time and cost

The owner report and live verification were recorded within the same morning; the timestamped messages place the later report-to-public-readback interval at approximately 6–10 minutes. That interval excludes earlier editorial work and is **not** a measurement of active engineering verification time.

Actual attributable labor, agent usage, CI charges and cost saved were not recorded as a complete comparable measure. Cost is unavailable, not zero. No claim of savings.

## What this case establishes

A passing test, source merge, authorized release and observed outcome are distinct. The required evidence changed the decision: the published artifact had to be re-read before the release could be called live.

### A separate product-code gate: a defect held before production

In a different owner-scoped operating workflow, a local regression revealed that an older decision could display source attribution from a newer, unrelated record. The identical reproduction on the original revision failed. The correction used that decision's actual recorded source basis and left unavailable attribution unknown. Generated histories, the existing scoped test suite and two targeted regression controls passed on both recorded Python runtimes; a non-author reader reviewed the change. The candidate remained held for its outstanding release proof. This is a concrete pre-release defect, not an escaped customer bug or a verified production fix. No fabricated customer report or cash effect is attached to it.

For product engineering with persistent data or paying customers, the same chain needs stronger role, version, state, live-effect and acceptance evidence. This static-publication example does not demonstrate those higher-consequence paths. A paying-customer application case with complete customer report, defect repro, independent review, release identity, post-release outcome and cost attribution is still an open evidence priority.

- [Proof gate](02-proof-gate.md)
- [Bug lifecycle](../practices/bug-lifecycle.md)
- [Deploy and rollback](../practices/deploy-and-rollback.md)
- [Operational evidence](../practices/operational-evidence.md)
- [Outcome measurement baseline](evidence/2026-11-30-30-day-baseline.md)
