"""Testes do leitor do automation.config.yml e do alinhamento entre o YAML e os workflows."""
import sys
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from automation_config import CONFIG_PATH, get_value, github_outputs, parse_config  # noqa: E402

WORKFLOWS = CONFIG_PATH.parent / ".github/workflows"
TEXT = CONFIG_PATH.read_text(encoding="utf-8")


class ReaderTest(unittest.TestCase):
    def test_real_file_is_valid(self) -> None:
        config = parse_config(TEXT)
        self.assertIn("enabled=true", github_outputs(config, "graph"))

    def test_typo_and_fake_boolean_fail(self) -> None:
        with self.assertRaises(ValueError):
            parse_config(TEXT.replace("graph:\n        enabled: true", "graph:\n        enabeld: true"))
        with self.assertRaises(ValueError):
            parse_config(TEXT.replace("graph:\n        enabled: true", 'graph:\n        enabled: "yes"'))


class GetTest(unittest.TestCase):
    def test_hook_values_are_readable_and_unknown_path_fails(self) -> None:
        config = parse_config(TEXT)
        self.assertEqual(get_value(config, "hooks.readme.enabled"), "true")
        self.assertTrue(get_value(config, "hooks.readme.config.script").endswith("render_profile.py"))
        with self.assertRaises(ValueError):
            get_value(config, "hooks.readme.nope")


class DriftTest(unittest.TestCase):
    def test_every_job_has_a_switch_and_needs_config(self) -> None:
        config = parse_config(TEXT)
        files = sorted(WORKFLOWS.glob("*.yml"))
        self.assertEqual({path.stem for path in files}, set(config["workflows"]))
        for path in files:
            jobs = yaml.safe_load(path.read_text(encoding="utf-8"))["jobs"]
            switched = set(jobs) - {"config"}
            self.assertEqual(switched, set(config["workflows"][path.stem]["jobs"]), path.name)
            for job_id in switched:
                needs = jobs[job_id].get("needs")
                if isinstance(needs, str):
                    needs = [needs]
                self.assertIn("config", needs or [], f"{path.name}: {job_id}")


if __name__ == "__main__":
    unittest.main()
