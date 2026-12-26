import json
import unittest
from pathlib import Path
from threading import Thread
from batch_runner import execute_batch
from client import ScenarioClient, ScenarioClientError
from server import create_server


class BatchTest(unittest.TestCase):
    def setUp(self):
        self.scenario = json.loads((Path(__file__).parent/"examples"/"scenario.json").read_text(encoding="utf-8"))
        self.entries = [{"id": "a", "scenario": self.scenario}, {"id": "invalid", "scenario": []},
                        {"id": "b", "scenario": self.scenario}]

    def test_order_failure_isolation_and_hash(self):
        report = execute_batch(self.entries, 2)
        self.assertEqual([row["id"] for row in report["results"]], ["a", "invalid", "b"])
        self.assertEqual(report["succeeded"], 2)
        self.assertEqual(report["failed"], 1)
        self.assertEqual(report["results"][0]["input_sha256"], report["results"][2]["input_sha256"])
        self.assertIn("engineering_analysis", report["results"][0]["report"])

    def test_batch_bounds(self):
        for values, workers in (([], 2), ([self.entries[0]]*2, 2), (self.entries, 0), (self.entries, 5)):
            with self.subTest(values=len(values), workers=workers), self.assertRaises(ValueError):
                execute_batch(values, workers)

    def test_http_batch_endpoint(self):
        server = create_server(0)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            client = ScenarioClient(server.server_port)
            result = client.batch(self.entries, 2)
            self.assertEqual(result["succeeded"], 2)
            with self.assertRaises(ScenarioClientError):
                client.batch([], 2)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
