"""Functional tests for the advanced domain workflow and its CLI."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from render_report import run
from report_cli import execute

ROOT = Path(__file__).resolve().parent


class WorkflowTest(unittest.TestCase):
    def test_domain_behavior(self):
        data = json.loads((ROOT / "examples" / "scenario.json").read_text(encoding="utf-8"))
        result = run(data)
        self.assertEqual(len(result["frames"]),3)
        self.assertTrue(result["all_edges"])
        self.assertNotEqual(result["frames"][0]["bounds"],result["frames"][1]["bounds"])

    def test_direct_execution(self):
        result = execute(ROOT / "examples" / "scenario.json")
        self.assertIsInstance(result, dict)
        json.dumps(result, allow_nan=False)

    def test_cli_report(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "report.json"
            process = subprocess.run(
                [sys.executable, str(ROOT / "report_cli.py"), "--output", str(target)],
                cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=15,
            )
            self.assertEqual(process.returncode, 0, process.stderr)
            self.assertEqual(json.loads(process.stdout), json.loads(target.read_text(encoding="utf-8")))

    def test_invalid_document(self):
        with tempfile.TemporaryDirectory() as directory:
            bad_input = Path(directory) / "malformed.json"
            bad_input.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                execute(bad_input)


if __name__ == "__main__":
    unittest.main()
