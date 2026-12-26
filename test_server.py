"""HTTP integration checks for the local scenario service."""
import json
import unittest
from threading import Thread
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import create_server, MAX_REQUEST_BYTES


class DashboardIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = create_server(0)
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = f"http://127.0.0.1:{cls.server.server_port}"

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def request_json(self, path, data=None):
        request = Request(self.base + path)
        if data is not None:
            request = Request(self.base + path, data=json.dumps(data).encode(), headers={"Content-Type": "application/json"})
        with urlopen(request, timeout=20) as response:
            return response.status, json.load(response)

    def test_assets_and_info(self):
        with urlopen(self.base + "/", timeout=3) as response:
            self.assertEqual(response.status, 200)
            self.assertIn(b"scenario-editor", response.read())
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
        status, info = self.request_json("/api/info")
        self.assertEqual(status, 200)
        self.assertTrue(info["title"])
        with urlopen(self.base + "/dashboard.js", timeout=3) as response:
            self.assertIn(b"runScenario", response.read())

    def test_real_workflow_request(self):
        _, sample = self.request_json("/api/scenario")
        status, response = self.request_json("/api/run", sample)
        self.assertEqual(status, 200)
        self.assertIsInstance(response["report"], dict)
        self.assertTrue(response["report"])

    def test_invalid_scenario(self):
        with self.assertRaises(HTTPError) as captured:
            self.request_json("/api/run", [])
        self.assertEqual(captured.exception.code, 400)

    def test_unknown_route_and_media_type(self):
        with self.assertRaises(HTTPError) as captured:
            self.request_json("/not-a-route")
        self.assertEqual(captured.exception.code, 404)
        request = Request(self.base + "/api/run", data=b"plain", headers={"Content-Type": "text/plain"})
        with self.assertRaises(HTTPError) as captured:
            urlopen(request, timeout=3)
        self.assertEqual(captured.exception.code, 415)


if __name__ == "__main__":
    unittest.main()
