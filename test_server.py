
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlparse, parse_qs
import json


class TestHandler(BaseHTTPRequestHandler):

    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)

        self.send_json(200, {
            "status": "ok",
            "method": "GET",
            "path": parsed.path,
            "parameters": params
        })

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length)

        content_type = self.headers.get("Content-Type", "")

        if "application/json" in content_type:
            try:
                data = json.loads(raw.decode("utf-8"))
            except (json.JSONDecodeError, UnicodeDecodeError):
                self.send_json(400, {"error": "Invalid JSON"})
                return
        else:
            data = parse_qs(raw.decode("utf-8", errors="replace"))

        self.send_json(200, {
            "status": "ok",
            "method": "POST",
            "received": data
        })

    def log_message(self, format, *args):
        print("[TEST SERVER]", format % args)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8888), TestHandler)
    print("Test server running at http://127.0.0.1:8888")
    print("Press CTRL+C to stop.")
    server.serve_forever()
