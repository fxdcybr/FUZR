import ipaddress
import socket
import subprocess
import time
from pathlib import Path
from urllib.parse import urlparse

import requests


WINDOWS_CRASH_CODES = {
    0xC0000005,
    0xC0000409,
    0xC0000374,
    0xC000001D,
    0xC0000094,
}


def run_process(target, inputs, timeout=2.0):
    """Run generated inputs against a local executable."""
    target_path = Path(target).expanduser().resolve()

    if not target_path.is_file():
        raise FileNotFoundError(f"Target executable not found: {target_path}")

    if timeout <= 0:
        raise ValueError("Timeout must be greater than zero.")

    results = []

    for index, fuzz_input in enumerate(inputs, start=1):
        result = {
            "case": index,
            "input": fuzz_input,
            "status": "ok",
            "return_code": None,
            "output": "",
            "error": "",
        }

        try:
            completed = subprocess.run(
                [str(target_path)],
                input=(fuzz_input + "\n").encode("utf-8", errors="replace"),
                capture_output=True,
                timeout=timeout,
                shell=False,
            )

            result["return_code"] = completed.returncode
            result["output"] = completed.stdout.decode(
                "utf-8", errors="replace"
            )[:1000]
            result["error"] = completed.stderr.decode(
                "utf-8", errors="replace"
            )[:1000]

            unsigned_code = completed.returncode & 0xFFFFFFFF
            sanitizer_output = (
                b"AddressSanitizer" in completed.stderr
                or b"stack-buffer-overflow" in completed.stderr
            )

            if (
                completed.returncode < 0
                or unsigned_code in WINDOWS_CRASH_CODES
                or sanitizer_output
            ):
                result["status"] = "crash"
            elif completed.returncode != 0:
                result["status"] = "nonzero_exit"

        except subprocess.TimeoutExpired:
            result["status"] = "timeout"
            result["error"] = f"Target exceeded {timeout} seconds."

        except OSError as exc:
            result["status"] = "execution_error"
            result["error"] = str(exc)

        results.append(result)
        print(
            f"\r[*] Processed {index}/{len(inputs)} test cases",
            end="",
            flush=True,
        )

    if results:
        print()

    return results


def _validate_lab_url(url):
    """Allow only URLs resolving to local/private lab addresses."""
    parsed = urlparse(url)

    if parsed.scheme not in {"http", "https"}:
        raise ValueError("Only HTTP and HTTPS URLs are supported.")

    if not parsed.hostname:
        raise ValueError("The URL must contain a hostname or IP address.")

    if parsed.username or parsed.password:
        raise ValueError("URLs containing credentials are not allowed.")

    try:
        addresses = {
            item[4][0]
            for item in socket.getaddrinfo(
                parsed.hostname,
                parsed.port or (443 if parsed.scheme == "https" else 80),
                type=socket.SOCK_STREAM,
            )
        }
    except socket.gaierror as exc:
        raise ValueError(f"Could not resolve target host: {exc}") from exc

    if not addresses:
        raise ValueError("The target host did not resolve to an IP address.")

    for address in addresses:
        ip = ipaddress.ip_address(address)
        if not (ip.is_private or ip.is_loopback or ip.is_link_local):
            raise ValueError(
                "HTTP fuzzing is restricted to local/private lab addresses."
            )


def run_http(
    url,
    parameter,
    inputs,
    timeout=3.0,
    delay=0.2,
    fixed_params=None,
):
    """Fuzz one GET parameter while preserving other query parameters."""
    if not parameter or not parameter.strip():
        raise ValueError("A query parameter name is required.")

    if timeout <= 0:
        raise ValueError("Timeout must be greater than zero.")

    if delay < 0:
        raise ValueError("Delay cannot be negative.")

    fixed_params = fixed_params or {}

    if not isinstance(fixed_params, dict):
        raise ValueError("Fixed parameters must be provided as a dictionary.")

    for key in fixed_params:
        if not isinstance(key, str) or not key.strip():
            raise ValueError("Fixed parameter names cannot be empty.")

    if parameter in fixed_params:
        raise ValueError(
            "The fuzzed parameter cannot also be a fixed parameter."
        )

    _validate_lab_url(url)

    results = []
    session = requests.Session()
    session.max_redirects = 0

    try:
        for index, fuzz_input in enumerate(inputs, start=1):
            result = {
                "case": index,
                "input": fuzz_input,
                "status": "ok",
                "http_status": None,
                "response_length": 0,
                "error": "",
            }

            try:
                request_params = dict(fixed_params)
                request_params[parameter] = fuzz_input

                response = session.get(
                    url,
                    params=request_params,
                    timeout=timeout,
                    allow_redirects=False,
                )

                result["http_status"] = response.status_code
                result["response_length"] = len(response.content)

                if 500 <= response.status_code <= 599:
                    result["status"] = "server_error"

            except requests.Timeout:
                result["status"] = "timeout"
                result["error"] = f"Request exceeded {timeout} seconds."

            except requests.RequestException as exc:
                result["status"] = "request_error"
                result["error"] = str(exc)

            results.append(result)
            print(
                f"\r[*] Processed {index}/{len(inputs)} test cases",
                end="",
                flush=True,
            )

            if delay:
                time.sleep(delay)

    finally:
        session.close()

    if results:
        print()

    return results
