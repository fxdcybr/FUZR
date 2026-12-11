<div align="center">

# FUZR

### Automated Fuzzing & Crash Analysis Framework

**Find. Fuzz. Fix.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![C](https://img.shields.io/badge/C-test%20targets-A8B9CC?logo=c&logoColor=black)
![Platform](https://img.shields.io/badge/platform-Kali%20Linux%20%7C%20Windows-lightgrey)

A lightweight Python fuzzing framework for local executables and HTTP GET parameters, with anomaly detection, input preservation, and JSON/HTML reporting.

</div>

---

## Overview

FUZR automates a basic fuzz-testing workflow:

1. Generate predefined and randomized test inputs.
2. Deliver inputs to a selected local executable or HTTP endpoint.
3. Observe process outcomes or HTTP responses.
4. Classify recognized anomalies.
5. Save JSON and HTML reports and preserve inputs associated with selected anomalies.

FUZR is an educational prototype designed to be small enough to understand, test, and extend.

| Mode | Target | Input delivery | Observations |
|---|---|---|---|
| Process | Local executable | Standard input | Recognized crashes, timeouts, abnormal exit codes |
| HTTP | Authorized local/private HTTP endpoint | One selected GET query parameter | HTTP 5xx responses, timeouts, request errors |

## Features

### Input generation
- Predefined test corpus and seeded random inputs.
- Configurable input count.
- Reproducible generation using a random seed.
- Boundary-length strings, special characters, malformed strings, and edge cases.

### Process mode
- Runs a local executable for each generated input.
- Sends each input through standard input.
- Applies a per-execution timeout.
- Recognizes selected operating-system crash codes and AddressSanitizer diagnostics.
- Records output, error text, and return codes.

### HTTP mode
- Sends GET requests to one selected query parameter.
- Preserves existing query parameters in the URL.
- Supports additional fixed query parameters using repeatable `--fixed-param` options.
- Configurable request count, timeout, and delay.
- Records HTTP status codes and response lengths.
- Restricts targets to loopback, private, or link-local IP addresses.

### Reporting
- JSON and HTML reports for each run.
- Execution settings and summary counts.
- Individual test results and error details.
- Preserves inputs associated with crashes, timeouts, and HTTP 5xx responses.

## Project structure

```text
FUZR/
├── fuzr/
│   ├── __init__.py
│   ├── cli.py
│   └── core/
│       ├── __init__.py
│       ├── generators.py
│       ├── runner.py
│       └── results.py
├── targets/
│   ├── c/
│   │   ├── vulnerable.c
│   │   ├── fixed.c
│   │   ├── crash_test.c
│   │   └── Makefile
│   └── web/
│       ├── README.md
│       └── test_server.py
├── corpus/
├── crashes/
├── reports/
├── tests/
│   ├── test_generators.py
│   └── test_runner.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/fxdcybr/FUZR.git
cd FUZR
```

### 2. Create and activate a virtual environment

**Windows PowerShell**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

**Kali Linux / Linux**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. View the CLI

```bash
python -m fuzr.cli --help
python -m fuzr.cli process --help
python -m fuzr.cli http --help
```

## CLI appearance

FUZR displays an ASCII banner when a fuzzing run starts:

```text
  ______ _   _ ______
 |  ____| | | |___  /
 | |__  | | | |  / /
 |  __| | | | | / /
 | |    | |_| |/ /__
 |_|     \___//_____|

       FIND. FUZZ. FIX.
```

ANSI colors are used in interactive terminals and omitted when output is redirected or `NO_COLOR` is set.

## Usage

### Process mode

Run a local executable repeatedly, passing each generated input through standard input.

**Linux / Kali**
```bash
python -m fuzr.cli process --target ./targets/c/vulnerable --count 100 --timeout 2 --seed 42
```

**Windows PowerShell**
```powershell
python -m fuzr.cli process --target .\targets\c\vulnerable.exe --count 100 --timeout 2 --seed 42
```

| Argument | Required | Default | Description |
|---|:---:|---:|---|
| `--target` | Yes | — | Executable path |
| `--count` | No | `100` | Number of generated inputs |
| `--timeout` | No | `2` | Timeout per execution, in seconds |
| `--seed` | No | `42` | Random seed |

### HTTP mode

HTTP mode fuzzes one GET query parameter. Existing query parameters in `--url` are retained. Additional fixed parameters can be supplied with `--fixed-param`.

**Generic example**
```bash
python -m fuzr.cli http \
  --url "http://127.0.0.1:8000/" \
  --param input \
  --count 50 \
  --timeout 3 \
  --delay 0.2 \
  --seed 42
```

**Example with additional required parameters**
```bash
python -m fuzr.cli http \
  --url "http://BWA-IP/mutillidae/index.php?page=user-info.php" \
  --param username \
  --fixed-param "password=test" \
  --fixed-param "user-info-php-submit-button=View Account Details" \
  --count 10 \
  --timeout 3 \
  --delay 0.5 \
  --seed 42
```

Replace `BWA-IP` with the address of your own isolated lab VM. The example uses dummy credentials; do not put real passwords, session cookies, or tokens in command arguments or reports.

| Argument | Required | Default | Description |
|---|:---:|---:|---|
| `--url` | Yes | — | Full HTTP endpoint URL; existing query string is retained |
| `--param` | Yes | — | The single query parameter to fuzz |
| `--fixed-param KEY=VALUE` | No | — | Additional fixed query parameter; repeat for multiple values |
| `--count` | No | `50` | Number of generated requests |
| `--timeout` | No | `3` | Timeout per request, in seconds |
| `--delay` | No | `0.2` | Delay between requests, in seconds |
| `--seed` | No | `42` | Random seed |

HTTP mode currently supports GET requests only. It does not submit POST bodies or automatically manage authentication.

## Building the C targets

The `targets/c/` directory contains sample programs:

| File | Purpose |
|---|---|
| `vulnerable.c` | Intentionally unsafe input handling for controlled testing |
| `fixed.c` | Safer version with input-length validation |
| `crash_test.c` | Deliberate crash fixture for validating crash classification |

### Kali Linux / Linux

Install GCC and Make if required:

```bash
sudo apt update
sudo apt install build-essential
```

Build the vulnerable and fixed targets:

```bash
make -C targets/c
```

Build the crash fixture:

```bash
gcc -Wall -Wextra -g -O0 targets/c/crash_test.c -o targets/c/crash_test
```

Build the vulnerable target with AddressSanitizer:

```bash
gcc -Wall -Wextra -g -O0 -fsanitize=address -fno-omit-frame-pointer \
  targets/c/vulnerable.c -o targets/c/vulnerable-asan
```

Build the fixed target with AddressSanitizer:

```bash
gcc -Wall -Wextra -g -O0 -fsanitize=address -fno-omit-frame-pointer \
  targets/c/fixed.c -o targets/c/fixed-asan
```

### Windows (MinGW-w64)

Compile the targets directly with GCC:

```powershell
gcc -Wall -Wextra -g -O0 .\targets\c\vulnerable.c -o .\targets\c\vulnerable.exe
gcc -Wall -Wextra -g -O0 .\targets\c\fixed.c -o .\targets\c\fixed.exe
gcc -Wall -Wextra -g -O0 .\targets\c\crash_test.c -o .\targets\c\crash_test.exe
```

AddressSanitizer availability depends on the compiler toolchain. The MinGW-w64 environment used during development did not provide the required ASan runtime; the Linux/Kali build was used for ASan validation.

## Local HTTP test server

A small local test server is included to validate HTTP mode without contacting another application.

**Terminal 1 — start the server**
```bash
python targets/web/test_server.py
```

**Terminal 2 — run FUZR**
```bash
python -m fuzr.cli http --url http://127.0.0.1:8000/ --param input --count 50 --timeout 3 --delay 0.2
```

The server returns HTTP 500 for the dedicated `TRIGGER_HTTP_500` fixture. This is an intentional test condition for checking FUZR's detection and reporting pipeline, not a real vulnerability.

## Result classification

| Status | Meaning |
|---|---|
| `ok` | The process completed with an accepted exit status, or the HTTP request did not return a 5xx status |
| `crash` | A recognized process crash condition or AddressSanitizer diagnostic was detected |
| `timeout` | The process or HTTP request exceeded its configured timeout |
| `server_error` | The HTTP server returned a 5xx response |
| `nonzero_exit` | The process returned a non-zero exit code not recognized as a crash |
| `execution_error` | The local executable could not be launched |
| `request_error` | The HTTP request failed for another request-related reason |

An anomaly is not automatically proof of an exploitable vulnerability. Results must be manually reviewed and reproduced. In particular, an HTTP 500 response is a server error, not by itself proof of SQL injection or another vulnerability.

## Reports

Every run creates two files under `reports/`:

- A `.json` file containing structured execution data.
- A `.html` file containing a browser-readable summary and findings.

Inputs associated with crashes, timeouts, and HTTP 5xx responses are saved under `crashes/`.

Open an HTML report:

**Linux**
```bash
xdg-open reports/<report-name>.html
```

**Windows PowerShell**
```powershell
start .\reports\<report-name>.html
```

Generated reports and crash inputs are local artifacts and are excluded from version control by default.

## Testing

Run the unit tests:

```bash
python -m unittest discover -s tests -v
```

The tests cover:
- Input count and validation.
- Deterministic generation using a seed.
- Fixed query parameter preservation.
- HTTP 5xx classification.
- Invalid HTTP runner options.
- Summary counting for execution errors.

Process and HTTP fixtures can also be used for end-to-end testing.

## Architecture

```mermaid
flowchart TD
    CLI["CLI<br/>fuzr/cli.py"] --> GEN["Input Generator<br/>core/generators.py"]
    GEN --> EXEC{"Execution Layer<br/>core/runner.py"}
    EXEC --> PROC["Process Runner"]
    EXEC --> HTTP["HTTP GET Runner"]
    PROC --> RESULTS["Result Summary and Reports<br/>core/results.py"]
    HTTP --> RESULTS
    RESULTS --> JSON["JSON Report"]
    RESULTS --> HTML["HTML Report"]
    RESULTS --> CRASH["Anomaly Input Preservation"]
```

| Module | Responsibility |
|---|---|
| `fuzr/cli.py` | CLI arguments, banner, and execution orchestration |
| `fuzr/core/generators.py` | Fixed and seeded-random input generation |
| `fuzr/core/runner.py` | Process execution and HTTP GET requests |
| `fuzr/core/results.py` | Result summaries, JSON/HTML reports, anomaly input preservation |

## Limitations

FUZR is an educational prototype, not a replacement for mature fuzzing frameworks or professional vulnerability scanners.

- HTTP mode supports GET requests only.
- One selected query parameter is fuzzed per run; additional query parameters can be held constant.
- No automatic crawling or endpoint discovery.
- No automatic login, session management, or authentication workflow.
- No POST body or multipart form fuzzing.
- No automatic exploit generation, crash minimization, or code coverage guidance.
- Process crash detection depends on recognizable exit conditions or diagnostic output. Memory corruption may not always cause a detectable crash, especially without instrumentation.
- HTTP 5xx responses and timeouts require manual investigation.

## Responsible use

Use FUZR only against local executables, applications you own, or systems for which you have explicit authorization. HTTP mode enforces a loopback/private/link-local address restriction as a basic safeguard, but this does not replace authorization or lab isolation. Keep intentionally vulnerable virtual machines isolated from untrusted networks.
