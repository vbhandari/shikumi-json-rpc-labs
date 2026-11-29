"""Verify the Lab 1.2 fixtures against the reference dispatcher."""

import json
import os
from pathlib import Path
import subprocess
import sys
import unittest


class ErrorBatchProbeTests(unittest.TestCase):
    def test_fixture_probe_matches_error_and_batch_observations(self):
        repo = Path(__file__).resolve().parents[1]
        fixtures = repo / "labs" / "01.2-errors-and-batches" / "files"
        env = os.environ.copy()
        env["PYTHONPATH"] = str(repo / "app")
        result = subprocess.run(
            [sys.executable, str(fixtures / "probe.py"), "--requests", str(fixtures / "requests.jsonl")],
            capture_output=True, text=True, encoding="utf-8", timeout=10, check=True, env=env,
        )
        responses = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(
            [(item["error"]["code"], item["id"]) for item in responses[:5]],
            [(-32700, None), (-32600, None), (-32601, 2), (-32602, 3), (-32001, "job-4")],
        )
        self.assertEqual([item["id"] for item in responses[5]], [4, 5])


if __name__ == "__main__":
    unittest.main()
