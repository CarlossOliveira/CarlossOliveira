"""Confirma que cada ruleset em .github/rulesets é JSON válido, no formato de exportação do GitHub."""
import json
import unittest
from pathlib import Path

RULESETS = Path(__file__).resolve().parents[3] / ".github/rulesets"
KEYS = {"name", "target", "enforcement", "conditions", "rules", "bypass_actors"}


class RulesetsTest(unittest.TestCase):
    def test_every_ruleset_is_complete(self) -> None:
        files = sorted(RULESETS.glob("*.json"))
        self.assertTrue(files)
        for path in files:
            ruleset = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(set(ruleset), KEYS, path.name)
            self.assertEqual(ruleset["name"], path.stem, path.name)
            self.assertIn(ruleset["enforcement"], ("active", "evaluate", "disabled"), path.name)


if __name__ == "__main__":
    unittest.main()
