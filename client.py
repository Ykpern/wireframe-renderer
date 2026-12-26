"""Typed HTTP client for the loopback scenario service."""
import argparse
import json
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


class ScenarioClientError(RuntimeError):
    """An invalid response, unavailable server or rejected scenario."""


class ScenarioClient:
    def __init__(self, port=8000, timeout=10):
        if not 1 <= port <= 65535 or timeout <= 0:
            raise ValueError("Invalid port or timeout")
        self.base_url = f"http://127.0.0.1:{port}"
        self.timeout = timeout

    def _request(self, path, data=None):
        body = None if data is None else json.dumps(data, allow_nan=False).encode("utf-8")
        request = Request(self.base_url + path, data=body, headers={
            "Accept": "application/json", "Content-Type": "application/json"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                if response.headers.get_content_type() != "application/json":
                    raise ScenarioClientError("Expected a JSON response")
                result = json.load(response)
        except HTTPError as error:
            with error:
                try:
                    detail = json.load(error).get("error", str(error))
                except (ValueError, AttributeError):
                    detail = str(error)
            raise ScenarioClientError(f"HTTP {error.code}: {detail}") from error
        except (URLError, TimeoutError, ValueError) as error:
            raise ScenarioClientError(str(error)) from error
        if not isinstance(result, dict):
            raise ScenarioClientError("Expected an object")
        return result

    def info(self):
        return self._request("/api/info")

    def scenario(self):
        return self._request("/api/scenario")

    def run(self, scenario):
        if not isinstance(scenario, dict):
            raise ValueError("Scenario must be a JSON object")
        response = self._request("/api/run", scenario)
        report = response.get("report")
        if not isinstance(report, dict):
            raise ScenarioClientError("Missing structured report")
        return report

    def batch(self, items, workers=2):
        return self._request("/api/batch", {"items": items, "workers": workers})


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--input", type=Path, help="JSON scenario; omit to fetch the sample from the server")
    parser.add_argument("--output", type=Path, help="Save the response as JSON")
    args = parser.parse_args(argv)
    try:
        client = ScenarioClient(args.port)
        scenario = json.loads(args.input.read_text(encoding="utf-8")) if args.input else client.scenario()
        result = json.dumps(client.run(scenario), ensure_ascii=False, indent=2, allow_nan=False)
        if args.output:
            args.output.write_text(result + "\n", encoding="utf-8")
        print(result)
    except (ScenarioClientError, OSError, ValueError) as exc:
        parser.exit(2, f"Client error: {exc}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
