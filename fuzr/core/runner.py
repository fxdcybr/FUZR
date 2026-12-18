
import ipaddress
import socket
import time
from urllib.parse import urlparse

import requests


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
    """Fuzz one HTTP parameter using GET, POST form, or POST JSON."""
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

    if not isinstance(timeout, (int, float)) or isinstance(timeout, bool) or not 1 <= timeout <= 60:
        raise ValueError("Timeout must be between 1 and 60 seconds.")

    if not isinstance(delay, (int, float)) or isinstance(delay, bool) or not 0.1 <= delay <= 30:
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

    try:
        for index, fuzz_input in enumerate(inputs, start=1):
            result = {
                "case": index,
                "input": fuzz_input,
                "status": "request_error",
                "http_status": None,
                "response_length": 0,
                "elapsed_seconds": None,
                "error": "",
            }

            request_data = dict(base_data)
            request_data[parameter] = fuzz_input
            started = time.perf_counter()

            try:
                if method == "GET":
                    response = session.get(
                        url,
                        params=request_data,
                        timeout=timeout,
                        allow_redirects=False,
                    )
                elif body_mode == "form":
                    response = session.post(
                        url,
                        data=request_data,
                        timeout=timeout,
                        allow_redirects=False,
                    )
                else:
                    response = session.post(
                        url,
                        json=request_data,
                        timeout=timeout,
                        allow_redirects=False,
                    )

                result["elapsed_seconds"] = round(
                    time.perf_counter() - started, 4
                )
                result["http_status"] = response.status_code
                result["response_length"] = len(response.content)
                result["status"] = _classify_status(response.status_code)

            except requests.Timeout:
                result["elapsed_seconds"] = round(
                    time.perf_counter() - started, 4
                )
                result["status"] = "timeout"
                result["error"] = f"Request exceeded {timeout} seconds."

            except requests.RequestException as exc:
                result["elapsed_seconds"] = round(
                    time.perf_counter() - started, 4
                )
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
