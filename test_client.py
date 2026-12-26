"""Start the real server and exercise the command-line client transport."""
import unittest
from threading import Thread
from server import create_server
from client import ScenarioClient, ScenarioClientError


class ClientTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.client = ScenarioClient(cls.server.server_port)

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def test_fetch_and_execute(self):
        self.assertTrue(self.client.info()["title"])
        scenario = self.client.scenario()
        report = self.client.run(scenario)
        self.assertIn("engineering_analysis", report)
        self.assertIsInstance(report["engineering_analysis"], dict)

    def test_error_handling(self):
        with self.assertRaises(ValueError):
            self.client.run([])
        with self.assertRaises(ScenarioClientError):
            self.client._request("/missing")


if __name__ == "__main__":
    unittest.main()
