"""Loopback-only HTTP adapter for a project's advanced scenario workflow."""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from render_report import run
from batch_runner import execute_batch

ROOT = Path(__file__).resolve().parent
MAX_REQUEST_BYTES = 256 * 1024
ASSETS = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/dashboard.js": ("dashboard.js", "text/javascript; charset=utf-8"),
    "/dashboard.css": ("dashboard.css", "text/css; charset=utf-8"),
}


def make_handler():
    class DashboardHandler(BaseHTTPRequestHandler):
        def log_message(self, format, *args):
            print("[dashboard]", format % args)

        def send_bytes(self, status, content, mime):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'")
            self.end_headers()
            self.wfile.write(content)

        def send_json(self, status, data):
            self.send_bytes(status, json.dumps(data, ensure_ascii=False, allow_nan=False).encode("utf-8"), "application/json; charset=utf-8")

        def do_GET(self):
            path = urlsplit(self.path).path
            if path == "/api/scenario":
                self.send_bytes(200, (ROOT / "examples" / "scenario.json").read_bytes(), "application/json; charset=utf-8")
            elif path == "/api/info":
                title = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()[0].lstrip("# ")
                self.send_json(200, {"title": title, "mode": "local workflow", "max_request_bytes": MAX_REQUEST_BYTES})
            elif path in ASSETS:
                filename, mime = ASSETS[path]
                self.send_bytes(200, (ROOT / "dashboard" / filename).read_bytes(), mime)
            else:
                self.send_json(404, {"error": "Route not found"})

        def do_POST(self):
            path = urlsplit(self.path).path
            lengths = self.headers.get_all("Content-Length", [])
            if self.headers.get("Transfer-Encoding") is not None or len(lengths) > 1:
                self.send_json(400, {"error": "Unsupported request framing"})
                return
            try:
                length = int(lengths[0]) if lengths else 0
                if length < 0:
                    raise ValueError("Negative length")
            except ValueError:
                self.send_json(400, {"error": "Invalid Content-Length"})
                return
            if length > MAX_REQUEST_BYTES:
                self.send_json(413, {"error": "Request exceeds size limit"})
                return
            # Consume a bounded body before returning route/media errors. Closing
            # a socket with unread request bytes can reset the response on Windows.
            self.connection.settimeout(5)
            try:
                body = self.rfile.read(length)
            except TimeoutError:
                self.send_json(408, {"error": "Request body timed out"})
                return
            except OSError:
                self.close_connection = True
                return
            if len(body) != length:
                self.send_json(400, {"error": "Incomplete request body"})
                return
            if path not in {"/api/run", "/api/batch"}:
                self.send_json(404, {"error": "Route not found"})
                return
            if self.headers.get("Content-Type", "").split(";")[0].strip().lower() != "application/json":
                self.send_json(415, {"error": "Content-Type must be application/json"})
                return
            if not body:
                self.send_json(400, {"error": "Scenario body required"})
                return
            try:
                data = json.loads(body)
                if not isinstance(data, dict):
                    raise ValueError("Scenario must be a JSON object")
                if path == "/api/batch":
                    self.send_json(200, execute_batch(data.get("items"), data.get("workers", 2)))
                    return
                report = run(data)
                if not isinstance(report, dict):
                    raise ValueError("Workflow must return an object")
                self.send_json(200, {"report": report})
            except (ValueError, KeyError, TypeError, IndexError, OSError, RuntimeError, ArithmeticError) as exc:
                self.send_json(400, {"error": str(exc)})

    return DashboardHandler


def create_server(port=8000):
    return ThreadingHTTPServer(("127.0.0.1", port), make_handler())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    with create_server(args.port) as server:
        print(f"Open http://127.0.0.1:{server.server_port}")
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
