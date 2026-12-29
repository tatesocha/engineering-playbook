"""Structure checks for the portable, non-executable operational workflow skill."""
from pathlib import Path
import json
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/operational-data-workflow/SKILL.md"
PRACTICE = ROOT / "practices/operational-data-workflow.md"
RECEIPT = ROOT / "templates/operational-data-adoption.md"

class OperationalDataWorkflowTests(unittest.TestCase):
    def test_discovery_and_pairing(self):
        skill = SKILL.read_text(encoding="utf-8")
        fields = re.match(r"^---\n(.*?)\n---\n", skill, re.S)
        self.assertIsNotNone(fields)
        self.assertIn("name: operational-data-workflow", fields.group(1))
        for path in ("operational-data-workflow.md", "operational-data-adoption.md"):
            self.assertIn(path, skill)
        for path in ("README.md", "CLAUDE.md"):
            self.assertIn("skills/operational-data-workflow/SKILL.md", (ROOT / path).read_text())
        for path in (PRACTICE, RECEIPT):
            self.assertIn("Date reflected:", path.read_text())

    def test_all_candidates_linked_without_dependency(self):
        practice = PRACTICE.read_text()
        for source in ("github.com/bitol-io/open-data-contract-standard",
                       "github.com/duckdb/duckdb", "github.com/dlt-hub/dlt",
                       "github.com/cloudevents/spec", "github.com/temporalio/sdk-python",
                       "github.com/OpenLineage/OpenLineage",
                       "github.com/scikit-learn/scikit-learn", "github.com/mlflow/mlflow"):
            self.assertIn(source, practice)

    def test_optional_receipt_default_hold(self):
        receipt = RECEIPT.read_text()
        for item in ("HOLD", "NOT_RUN", "independent readback",
                     "all eligible", "authorization", "native baseline"):
            self.assertIn(item, receipt)
        self.assertIn("does not authorize", receipt)
        self.assertIn("NOT_RUN", PRACTICE.read_text())

    def test_route_and_plugin_metadata(self):
        for path in (".claude-plugin/plugin.json", ".claude-plugin/marketplace.json"):
            source = json.loads((ROOT / path).read_text())
            description = source["description"] if "description" in source else source["plugins"][0]["description"]
            self.assertIn("operational", description)
        self.assertIn("operational-data-adoption.md", (ROOT / "templates/README.md").read_text())
        for path in ("practices/contract-testing.md", "practices/evidence-contract.md",
                     "practices/operational-evidence.md", "practices/testing.md", "practices/dependencies.md"):
            self.assertIn("operational-data-workflow.md", (ROOT / path).read_text())
