"""Keep the published anonymous baseline's arithmetic and retention checkable."""
from pathlib import Path
import hashlib
import re
import statistics
import unittest
ROOT = Path(__file__).resolve().parents[1]
class PublicOutcomeBaseline(unittest.TestCase):
    def test_anonymous_rows_reconcile_to_published_buckets_and_total(self):
        text = (ROOT / "case-studies/evidence/2026-11-30-30-day-baseline.md").read_text()
        part = text.split("### Anonymized individual elapsed observations", 1)[1].split("### Direct proof examples", 1)[0]
        raw = re.findall(r"^\| (C\d{2}) \| (\d+) \| (\d+) \|$", part, re.M)
        self.assertEqual(len(raw), 20)
        self.assertEqual(len({row[0] for row in raw}), 20)
        bins = {k: [] for k in range(1,6)}
        for _, k, elapsed in raw:
            bins[int(k)].append(int(elapsed))
        self.assertEqual([len(bins[k]) for k in range(1,6)], [2,4,0,11,3])
        self.assertEqual([statistics.median(bins[k]) if bins[k] else None for k in range(1,6)], [3151,4392,None,189,476])
        values = [v for group in bins.values() for v in group]
        self.assertEqual((min(values), statistics.median(values), max(values)), (9,393.5,850628))
        summary = text.split("### Anonymized weekly bins", 1)[1].split("### Anonymized individual elapsed observations",1)[0]
        for literal in ("| Nov 30–Dec 6 | 2 | 3,151 |","| Dec 7–13 | 4 | 4,392 |","| Dec 14–20 | 0 | Not applicable |","| Dec 21–27 | 11 | 189 |","| Dec 28–29 | 3 | 476 |","**20** | **393.5"):
            self.assertIn(literal,summary)
    def test_previous_readme_preserved_in_reference(self):
        archived = (ROOT / "REFERENCE.md").read_bytes().split(b"\n\n", 1)[1]
        # Original Git blob SHA from pinned pre-reorganization main.
        expected = "f02fec46c15acd504e21c2dca47c45723e4828b8"
        self.assertEqual(hashlib.sha1(f"blob {len(archived)}\0".encode() + archived).hexdigest(), expected)


    def test_flagship_case_has_evidence_stages_and_explicit_limits(self):
        case = (ROOT / "case-studies/06-from-bug-report-to-verified-production-fix.md").read_text()
        readme = (ROOT / "README.md").read_text()
        self.assertEqual(re.findall(r"^## (\d+)\.", case, re.M), [str(i) for i in range(1,10)])
        for required in ("owner-reported", "not a verified paying-customer complaint", "cost is unavailable", "not an escaped customer bug"):
            self.assertIn(required.lower(), case.lower())
        self.assertIn("case-studies/06-from-bug-report-to-verified-production-fix.md", readme)
        self.assertNotIn("rather than competing for the repository's identity", readme)
        self.assertNotIn("No existing guide, skill, template, script or case study has been removed or moved", readme)
