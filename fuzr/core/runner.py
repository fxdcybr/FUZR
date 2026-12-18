"""HTTP execution and response analysis for FUZR."""

import hashlib
import html
import ipaddress
import json
import re
import socket
import time
from urllib.parse import quote, quote_plus, urlparse

import requests


# These expressions look for identifiable error/debug output rather than
# generic words such as "error" or "failed", which create excessive noise.
ERROR_SIGNATURES = {
    "sql_error": re.compile(
        r"(?:"
        r"You have an error in your SQL syntax|"
        r"mysql_(?:fetch|query|connect|num_rows|result)|"
        r"mysqli?_\w+\s*\(|"
        r"SQLSTATE\[[0-9A-Z]+\]|"
        r"PDOException\s*:\s*SQLSTATE|"
        r"ORA-\d{5}|PLS-\d{5}|"
        r"PostgreSQL.{0,100}\bERROR\b|"
        r"psycopg2\.(?:errors\.)?\w+|"
        r"pg_query\s*\(|pg_exec\s*\(|"
        r"sqlite3?\.(?:OperationalError|DatabaseError|IntegrityError)|"
        r"SQLite(?:3)?::(?:SQLException|Exception)|"
        r"(?:near|at)\s+\"[^\"]+\":\s*syntax error|"
        r"Unclosed quotation mark after the character string|"
        r"Microsoft OLE DB Provider for SQL Server|"
        r"ODBC SQL Server Driver|SqlException\s*:|"
        r"Incorrect syntax near\s+['\"]|"
        r"DB2 SQL error|SQLCODE\s*=-?\d+|SQLSTATE\s*=\s*[0-9A-Z]+"
        r")",
        re.IGNORECASE | re.DOTALL,
    ),
    "database_error": re.compile(
        r"(?:"
        r"Mongo(?:Server)?Error\s*:|MongoDB\s+(?:exception|error)|"
        r"Redis(?:Error|Exception)\s*:|"
        r"Cassandra(?:Exception|Error)\s*:|"
        r"Elasticsearch(?:Exception|Error)\s*:|"
        r"com\.mongodb\.\w+Exception|"
        r"org\.mongodb\.driver\.\w+"
        r")",
        re.IGNORECASE,
    ),
    "stack_trace": re.compile(
        r"(?:"
        r"Traceback\s*\(most recent call last\):|"
        r"Stack trace:\s*(?:\n|\\n)|"
        r"\bat\s+[\w$./<>-]+\([^\r\n)]*:\d+(?::\d+)?\)|"
        r"\bat\s+[\w.$<>-]+\s*\([^)]*\.(?:java|cs|js|ts|php):\d+\)|"
        r"\bCaused by:\s+[\w.$]+(?:Exception|Error)|"
        r"\bfrom\s+.+?:\d+:in\s+[`']|"
        r"\bgoroutine\s+\d+\s+\[[^]]+\]:|"
        r"\bthread\s+['\"].+?['\"]\s+panicked at\s+|"
        r"#\d+\s+.+?\(\d+\)\s*:"
        r")",
        re.IGNORECASE | re.MULTILINE,
    ),
    "application_exception": re.compile(
        r"(?:"
        r"Unhandled\s+(?:Exception|PromiseRejection)|"
        r"Uncaught\s+(?:Exception|Error|Throwable)|"
        r"System\.NullReferenceException|"
        r"System\.InvalidOperationException|"
        r"java\.lang\.(?:NullPointerException|RuntimeException|IllegalArgumentException)|"
        r"(?<![\\\w])(?:TypeError|ReferenceError|RangeError|SyntaxError|RuntimeError|KeyError|"
        r"IndexError|AttributeError|ValueError|NameError|ImportError|OSError)\b:\s|"
        r"(?:Fatal error|Parse error):\s|"
        r"panic:\s+runtime error|"
        r"\b(?:NullPointerException|NullReferenceException|ClassCastException|"
        r"ArrayIndexOutOfBoundsException|IndexOutOfBoundsException|"
        r"IllegalStateException|ArgumentException|InvalidOperationException)\b"
        r")",
        re.IGNORECASE,
    ),
    "template_error": re.compile(
        r"(?:"
        r"jinja2\.(?:exceptions\.)?(?:TemplateSyntaxError|UndefinedError)|"
        r"TemplateSyntaxError|UndefinedError|"
        r"Twig\\Error\\\w+|Twig\\Error\\SyntaxError|"
        r"Unknown\s+\"[^\"]+\"\s+(?:function|filter|test)|"
        r"Smarty_(?:Compiler|Exception)|Smarty error|"
        r"freemarker\.(?:core|template)\.(?:\w+Exception|ParseException|TemplateException)|"
        r"VelocityException|PebbleException|Thymeleaf.*TemplateProcessingException"
        r")",
        re.IGNORECASE,
    ),
    "parser_error": re.compile(
        r"(?:"
        r"JSONDecodeError|json\.decoder\.JSONDecodeError|"
        r"Unexpected token .{0,40} in JSON|Unexpected end of JSON input|"
        r"XMLSyntaxError|SAXParseException|XmlException|"
        r"not well-formed \(invalid token\)|Premature end of data in tag|"
        r"YAML(?:\.\w+)?Error|ParserError:\s|"
        r"SyntaxError:\s+Unexpected token|"
        r"Invalid JSON (?:payload|request|body)|Malformed JSON"
        r")",
        re.IGNORECASE,
    ),
    "filesystem_error": re.compile(
        r"(?:"
        r"No such file or directory|FileNotFoundError|"
        r"PermissionError: \[Errno 13\]|Permission denied:\s*['\"]|"
        r"java\.io\.FileNotFoundException|"
        r"java\.nio\.file\.(?:NoSuchFileException|AccessDeniedException)|"
        r"failed to open stream:|failed to open directory:|"
        r"include\([^)]*\): failed to open stream|"
        r"The system cannot find the (?:file|path) specified"
        r")",
        re.IGNORECASE,
    ),
    "ldap_error": re.compile(
        r"(?:"
        r"LDAP_(?:INVALID_CREDENTIALS|INVALID_DN_SYNTAX|NO_SUCH_OBJECT|SERVER_DOWN)|"
        r"javax\.naming\.directory\.\w+Exception|"
        r"Invalid DN syntax|LDAP error code\s*\d+|"
        r"ldap_bind\(\) failed|ldap_search\(\) failed"
        r")",
        re.IGNORECASE,
    ),
    "debug_disclosure": re.compile(
        r"(?:"
        r"You'?re seeing this error because you have DEBUG\s*=\s*True|"
        r"DEBUG\s*=\s*True|Werkzeug Debugger|"
        r"The error occurred in ['\"].+?['\"] on line \d+|"
        r"Whoops! There was an error|Laravel Ignition|"
        r"Symfony Exception|ASP\.NET.*(?:Server Error|Runtime Error)|"
        r"Whitelabel Error Page|This application has no explicit mapping for /error"
        r")",
        re.IGNORECASE,
    ),
    "configuration_disclosure": re.compile(
        r"(?:"
        r"APP_KEY\s*=\s*base64:|"
        r"DB_PASSWORD\s*=|DATABASE_URL\s*=\s*['\"]?\w+://|"
        r"SECRET_KEY\s*=\s*['\"][^'\"]{8,}|"
        r"AWS_SECRET_ACCESS_KEY\s*=|"
        r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
        r")",
        re.IGNORECASE,
    ),
}


def validate_target_url(url: str) -> None:
    """Allow HTTP(S) targets resolving exclusively to local/private addresses."""
    if not isinstance(url, str) or not url.strip():
        raise ValueError("A target URL is required.")

    try:
        parsed = urlparse(url.strip())
        port = parsed.port
    except ValueError as exc:
        raise ValueError(f"Invalid target URL: {exc}") from exc

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")
    if not parsed.hostname:
        raise ValueError("The URL must contain a hostname or IP address.")
    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")

    port = port or (443 if parsed.scheme == "https" else 80)

    try:
        addresses = {
            item[4][0]
            for item in socket.getaddrinfo(
                parsed.hostname,
                port,
                type=socket.SOCK_STREAM,
            )
        }
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve target host: {exc}") from exc

    if not addresses:
        raise ValueError("The target host did not resolve.")

    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not (ip.is_private or ip.is_loopback or ip.is_link_local):
            raise ValueError(
                "FUZR only permits local/private lab targets. "
                "Public internet addresses are not allowed."
            )


def _classify_status(status_code: int) -> str:
    """Classify an HTTP response for the FUZR report."""
    if 200 <= status_code < 400:
        return "ok"
    if status_code in {408, 429}:
        return "warning"
    if 400 <= status_code < 500:
        return "client_error"
    if 500 <= status_code < 600:
        return "server_error"
    return "unexpected_status"


def _response_text(response) -> str:
    """Return response text safely, including non-UTF8 response bodies."""
    try:
        value = response.text
        if value is not None:
            return str(value)
    except (AttributeError, TypeError, UnicodeError):
        pass

    content = getattr(response, "content", b"")
    if isinstance(content, bytes):
        return content.decode("utf-8", errors="replace")
    return str(content or "")


def _response_length(response) -> int:
    """Return response body length in bytes."""
    content = getattr(response, "content", b"")
    if isinstance(content, bytes):
        return len(content)
    if isinstance(content, str):
        return len(content.encode("utf-8", errors="replace"))
    return len(_response_text(response).encode("utf-8", errors="replace"))


def _detect_error_signatures(response_body: str) -> list[str]:
    """Return recognized error/disclosure categories found in response text."""
    if not isinstance(response_body, str) or not response_body:
        return []

    # Decode common HTML entities before matching. Keep the original response
    # unchanged for hashing and reporting.
    searchable = html.unescape(response_body)
    matches = []

    for category, pattern in ERROR_SIGNATURES.items():
        if pattern.search(searchable):
            matches.append(category)

    return matches


def _send_request(session, url, request_data, method, body_mode, timeout):
    """Send one HTTP request using the selected input mode."""
    if method == "GET":
        return session.get(
            url,
            params=request_data,
            timeout=timeout,
            allow_redirects=False,
        )

    if body_mode == "form":
        return session.post(
            url,
            data=request_data,
            timeout=timeout,
            allow_redirects=False,
        )

    return session.post(
        url,
        json=request_data,
        timeout=timeout,
        allow_redirects=False,
    )


def _reflection_variants(fuzz_input: str) -> list[str]:
    """Return common literal/encoded forms in which an application may echo input."""
    if not isinstance(fuzz_input, str) or len(fuzz_input) < 4:
        return []

    candidates = (
        fuzz_input,
        html.escape(fuzz_input, quote=True),
        html.escape(fuzz_input, quote=False),
        json.dumps(fuzz_input, ensure_ascii=True)[1:-1],
        json.dumps(fuzz_input, ensure_ascii=False)[1:-1],
        quote(fuzz_input, safe=""),
        quote_plus(fuzz_input, safe=""),
    )
    # Longest-first prevents a short literal (for example '&') from being
    # removed before its escaped representation (for example '&amp;').
    return sorted({value for value in candidates if value}, key=len, reverse=True)


def _remove_reflected_input(response, response_body: str, fuzz_input: str):
    """Remove recognisable echoed input from a copy of the body for size analysis.

    The original body and response length remain unchanged for reporting and
    hashing. Only exact, HTML-escaped, JSON-escaped, and URL-encoded forms are
    removed from the comparison copy. This prevents ordinary reflection from
    being mistaken for an unexpected response-size increase.
    """
    normalized_body = response_body
    occurrences = 0
    removed_bytes = 0

    encoding = getattr(response, "encoding", None)
    if not isinstance(encoding, str) or not encoding.strip():
        encoding = "utf-8"

    for variant in _reflection_variants(fuzz_input):
        count = normalized_body.count(variant)
        if not count:
            continue
        normalized_body = normalized_body.replace(variant, "")
        occurrences += count
        try:
            removed_bytes += len(variant.encode(encoding, errors="replace")) * count
        except LookupError:
            removed_bytes += len(variant.encode("utf-8", errors="replace")) * count

    # Use the response's decoded textual representation to avoid subtracting
    # more bytes than are present when an unusual charset replaces characters.
    try:
        body_length = len(response_body.encode(encoding, errors="replace"))
        normalized_length = len(normalized_body.encode(encoding, errors="replace"))
        removed_bytes = min(removed_bytes, max(0, body_length - normalized_length))
    except LookupError:
        body_length = len(response_body.encode("utf-8", errors="replace"))
        normalized_length = len(normalized_body.encode("utf-8", errors="replace"))
        removed_bytes = min(removed_bytes, max(0, body_length - normalized_length))

    return normalized_body, occurrences, removed_bytes


def _analyze_response(
    response,
    fuzz_input,
    baseline_length,
    baseline_elapsed,
    elapsed=None,
):
    """Analyse response evidence without treating reflected bytes as anomalies."""
    length = _response_length(response)
    body = _response_text(response)
    findings = []

    _, echo_occurrences, echoed_input_bytes = _remove_reflected_input(
        response, body, fuzz_input
    )
    reflected = echo_occurrences > 0

    # Keep the true response length for the report, but compare the residual
    # response size after subtracting only the echoed fuzz-input representation.
    adjusted_length = max(0, length - echoed_input_bytes)
    raw_length_delta = None
    adjusted_length_delta = None
    if baseline_length is not None:
        raw_length_delta = length - baseline_length
        adjusted_length_delta = adjusted_length - baseline_length
        threshold = max(100, int(baseline_length * 0.20))
        if abs(adjusted_length_delta) >= threshold:
            findings.append("response_length_anomaly")

    if reflected:
        findings.append("input_reflection")

    error_signatures = _detect_error_signatures(body)
    if error_signatures:
        findings.append("error_signature")

    timing_threshold = None
    timing_anomaly = False
    if baseline_elapsed is not None:
        timing_threshold = max(baseline_elapsed * 3, baseline_elapsed + 1.0)
        if elapsed is not None and elapsed >= timing_threshold:
            timing_anomaly = True
            findings.append("timing_anomaly")

    content = getattr(response, "content", b"")
    hash_bytes = content if isinstance(content, bytes) else body.encode("utf-8", errors="replace")
    response_hash = hashlib.sha256(hash_bytes).hexdigest()

    return {
        "findings": findings,
        "reflected": reflected,
        "error_signatures": error_signatures,
        # Backwards-compatible key now means echo-adjusted baseline delta.
        "baseline_length_delta": adjusted_length_delta,
        "raw_baseline_length_delta": raw_length_delta,
        "adjusted_response_length": adjusted_length,
        "echoed_input_bytes_removed": echoed_input_bytes,
        "echoed_input_occurrences": echo_occurrences,
        "response_hash": response_hash,
        "timing_threshold": timing_threshold,
        "timing_anomaly": timing_anomaly,
    }


def run_http(
    url,
    parameter,
    inputs,
    method="GET",
    body_mode="query",
    base_data=None,
    timeout=5.0,
    delay=0.5,
):
    """Fuzz one HTTP parameter using GET, POST form, or POST JSON.

    A baseline request is sent before the fuzz cases. The baseline is not
    included in the returned fuzz results. The public function signature and
    result keys are kept compatible with the existing FUZR CLI/report layer.
    """
    if not isinstance(parameter, str) or not parameter.strip():
        raise ValueError("A parameter or JSON field name is required.")
    if method not in {"GET", "POST"}:
        raise ValueError("Method must be GET or POST.")
    if body_mode not in {"query", "form", "json"}:
        raise ValueError("Body mode must be query, form, or json.")
    if method == "GET" and body_mode != "query":
        raise ValueError("GET requests must use query mode.")
    if method == "POST" and body_mode not in {"form", "json"}:
        raise ValueError("POST requests must use form or json mode.")
    if (
        not isinstance(timeout, (int, float))
        or isinstance(timeout, bool)
        or not 1 <= timeout <= 60
    ):
        raise ValueError("Timeout must be between 1 and 60 seconds.")
    if (
        not isinstance(delay, (int, float))
        or isinstance(delay, bool)
        or not 0.1 <= delay <= 30
    ):
        raise ValueError("Delay must be between 0.1 and 30 seconds.")
    if not isinstance(inputs, (list, tuple)) or not inputs:
        raise ValueError("At least one input is required.")
    if not all(isinstance(value, str) for value in inputs):
        raise ValueError("All fuzz inputs must be strings.")

    base_data = {} if base_data is None else base_data
    if not isinstance(base_data, dict):
        raise ValueError("Preserved fields must be supplied as a dictionary.")
    if not all(isinstance(key, str) for key in base_data):
        raise ValueError("Preserved field names must be strings.")
    if parameter in base_data:
        raise ValueError("The fuzzed parameter cannot also be a preserved field.")

    validate_target_url(url)

    results = []
    session = requests.Session()
    session.max_redirects = 0
    baseline_length = None
    baseline_elapsed = None
    baseline_error = None
    baseline_status = None

    baseline_data = dict(base_data)
    baseline_data[parameter] = ""

    try:
        baseline_started = time.perf_counter()
        try:
            baseline_response = _send_request(
                session, url, baseline_data, method, body_mode, timeout
            )
            baseline_elapsed = round(time.perf_counter() - baseline_started, 4)
            baseline_length = _response_length(baseline_response)
            baseline_status = baseline_response.status_code
        except requests.RequestException as exc:
            baseline_error = str(exc)

        for index, fuzz_input in enumerate(inputs, start=1):
            result = {
                "case": index,
                "input": fuzz_input,
                "status": "request_error",
                "http_status": None,
                "response_length": 0,
                "elapsed_seconds": None,
                "error": "",
                "findings": [],
                "reflected": False,
                "error_signatures": [],
                "baseline_length_delta": None,
                "raw_baseline_length_delta": None,
                "adjusted_response_length": None,
                "echoed_input_bytes_removed": 0,
                "echoed_input_occurrences": 0,
                "response_hash": "",
                "timing_threshold": None,
                "timing_anomaly": False,
                "baseline_error": baseline_error or "",
                "baseline_status": baseline_status,
            }

            request_data = dict(base_data)
            request_data[parameter] = fuzz_input
            started = time.perf_counter()

            try:
                response = _send_request(
                    session, url, request_data, method, body_mode, timeout
                )
                elapsed = round(time.perf_counter() - started, 4)
                result["elapsed_seconds"] = elapsed
                result["http_status"] = response.status_code
                result["response_length"] = _response_length(response)
                result["status"] = _classify_status(response.status_code)

                result.update(
                    _analyze_response(
                        response,
                        fuzz_input,
                        baseline_length,
                        baseline_elapsed,
                        elapsed,
                    )
                )

            except requests.Timeout:
                result["elapsed_seconds"] = round(time.perf_counter() - started, 4)
                result["status"] = "timeout"
                result["error"] = f"Request exceeded {timeout} seconds."
            except requests.RequestException as exc:
                result["elapsed_seconds"] = round(time.perf_counter() - started, 4)
                result["status"] = "request_error"
                result["error"] = str(exc)

            results.append(result)
            print(
                f"\r[*] Processed {index}/{len(inputs)} test cases",
                end="",
                flush=True,
            )
            if index < len(inputs):
                time.sleep(delay)

    finally:
        session.close()

    if results:
        print()
    return results
