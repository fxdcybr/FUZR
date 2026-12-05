"""Process and HTTP fuzzing runners."""
import subprocess
import time
from pathlib import Path

import requests

from fuzr.core.generators import generate_inputs
from fuzr.core.results import save_report


def run_process_fuzzing(target, iterations=100, timeout=2.0):
    target = Path(target).resolve()
    if not target.is_file():
        raise FileNotFoundError(f"Target executable not found: {target}")

    results = []
    for test_number, payload in enumerate(generate_inputs(iterations), start=1):
        try:
            completed = subprocess.run(
                [str(target)],
                input=payload.encode("utf-8", errors="replace") + b"\n",
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                timeout=timeout,
                check=False,
            )
            crashed = completed.returncode < 0
            results.append({
                "test": test_number,
                "input": repr(payload),
                "return_code": completed.returncode,
                "anomaly": crashed,
                "type": "signal_termination" if crashed else "normal_exit",
                "stderr": completed.stderr.decode("utf-8", errors="replace")[-1000:],
            })
        except subprocess.TimeoutExpired:
            results.append({
                "test": test_number,
                "input": repr(payload),
                "anomaly": True,
                "type": "timeout",
            })

    return save_report("process", str(target), results)


def run_http_fuzzing(url, parameter, iterations=20, timeout=5.0, delay=0.5):
    """Send low-rate GET requests to one explicitly selected parameter."""
    results = []
    session = requests.Session()

    for test_number, payload in enumerate(generate_inputs(iterations), start=1):
        try:
            response = session.get(
                url,
                params={parameter: payload},
                timeout=timeout,
                allow_redirects=False,
                headers={"User-Agent": "FUZR-educational-fuzzer/0.1"},
            )
            anomaly = response.status_code >= 500
            results.append({
                "test": test_number,
                "input": repr(payload),
                "status_code": response.status_code,
                "response_bytes": len(response.content),
                "anomaly": anomaly,
                "type": "http_server_error" if anomaly else "http_response",
            })
        except requests.Timeout:
            results.append({
                "test": test_number,
                "input": repr(payload),
                "anomaly": True,
                "type": "timeout",
            })
        except requests.RequestException as exc:
            results.append({
                "test": test_number,
                "input": repr(payload),
                "anomaly": True,
                "type": "request_error",
                "error": str(exc),
            })
        time.sleep(max(0.0, delay))

    return save_report("http", url, results)
