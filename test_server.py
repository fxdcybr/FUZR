"""Local-only HTTP fixture server for validating FUZR response detection.

This server simulates error messages in HTTP responses. It does not execute
SQL, access files, query LDAP, or expose a real application vulnerability.
"""

from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse
import json


TRIGGER_RESPONSES = {
    "TRIGGER_SQL_ERROR": (
        500,
        {
            "error": "Database error",
            "details": (
                "You have an error in your SQL syntax; "
                "check the manual for your MySQL server version."
            ),
        },
    ),
    "TRIGGER_APP_EXCEPTION": (
        500,
        {
            "error": "Application exception",
            "details": "RuntimeError: Intentional simulated application exception",
        },
    ),
    "TRIGGER_STACK_TRACE": (
        500,
        {
            "error": "Stack trace fixture",
            "details": (
                "Traceback (most recent call last):\\n"
                "  File 'test_server.py', line 1, in do_GET\\n"
                "RuntimeError: Intentional simulated stack trace"
            ),
        },
    ),
    "TRIGGER_TEMPLATE_ERROR": (
        500,
        {
            "error": "Template error fixture",
            "details": "jinja2.exceptions.TemplateSyntaxError: unexpected end of template",
        },
    ),
    "TRIGGER_PARSER_ERROR": (
        400,
        {
            "error": "Parser error fixture",
            "details": "JSONDecodeError: Expecting value: line 1 column 1 (char 0)",
        },
    ),
    "TRIGGER_FILESYSTEM_ERROR": (
        500,
        {
            "error": "File-system error fixture",
            "details": "FileNotFoundError: [Errno 2] No such file or directory: '/fixture/missing'",
        },
    ),
    "TRIGGER_LDAP_ERROR": (
        401,
        {
            "error": "Directory-service error fixture",
            "details": "LDAP_INVALID_CREDENTIALS: simulated directory-service response",
        },
    ),
    "TRIGGER_DEBUG_DISCLOSURE": (
        500,
        {
            "error": "Debug page fixture",
            "details": "You're seeing this error because you have DEBUG = True",
        },
    ),
}


class TestHandler(BaseHTTPRequestHandler):
    def send_json(self, status, data):
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def get_values(self, data):
        values = []
        if isinstance(data, dict):
            for value in data.values():
                values.extend(self.get_values(value))
        elif isinstance(data, (list, tuple)):
            for value in data:
                values.extend(self.get_values(value))
        elif isinstance(data, str):
            values.append(data)
        return values

    def handle_test_input(self, data):
        values = self.get_values(data)
        for trigger, (status, body) in TRIGGER_RESPONSES.items():
            if trigger in values:
                self.send_json(status, body)
                return True
        return False

    def do_GET(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query, keep_blank_values=True)
        if self.handle_test_input(params):
            return
        self.send_json(200, {
            "status": "ok",
            "method": "GET",
            "path": parsed.path,
            "parameters": params,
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
            data = parse_qs(raw.decode("utf-8", errors="replace"), keep_blank_values=True)

        if self.handle_test_input(data):
            return
        self.send_json(200, {"status": "ok", "method": "POST", "received": data})

    def log_message(self, format_string, *args):
        print("[TEST SERVER]", format_string % args)


if __name__ == "__main__":
    server = HTTPServer(("127.0.0.1", 8888), TestHandler)
    print("FUZR local test server: http://127.0.0.1:8888")
    print("Simulated response fixtures:")
    for trigger in TRIGGER_RESPONSES:
        print(f"  - {trigger}")
    print("Press CTRL+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping test server...")
        server.server_close()
