<div align="center">

# FUZR

### Automated Fuzzing & Crash Analysis Framework

**Find. Fuzz. Fix.**

![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![C](https://img.shields.io/badge/C-test%20targets-A8B9CC?logo=c&logoColor=black)
![Platform](https://img.shields.io/badge/platform-Kali%20Linux%20%7C%20Windows-lightgrey)

A lightweight, modular Python fuzzing framework for local executables and HTTP parameters, with crash detection, anomaly preservation, and JSON/HTML reporting.

</div>

---

## 📑 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Project Structure](#-project-structure)
- [Installation](#-installation)
- [Usage](#-usage)
  - [Process Mode](#process-mode)
  - [HTTP Mode](#http-mode)
- [Building the C Targets](#-building-the-c-targets)
- [Local HTTP Testing](#-local-http-testing)
- [Result Classification](#-result-classification)
- [Reports](#-reports)
- [Testing](#-testing)
- [Architecture](#-architecture)
- [Limitations](#-limitations)
- [Future Improvements](#-future-improvements)
- [Responsible Use](#-responsible-use)

---

## 🔍 Overview

FUZR automates the repetitive parts of basic fuzz testing: generating test inputs, delivering them to a target, observing how the target behaves, classifying the outcome, and writing the results to structured reports. Inputs that trigger crashes, timeouts, or HTTP server errors are preserved for later review.

FUZR provides two execution modes:

| Mode | Target | Delivery | Observes |
|---|---|---|---|
| **Process Mode** | Local executable | Generated input via standard input | Crashes, timeouts, abnormal exit conditions |
| **HTTP Mode** | HTTP endpoint | Generated value in one GET query parameter | Status codes, response information, timeouts, request errors |

The project is intentionally small and modular, so each stage of the pipeline (generation, execution, classification, reporting) is easy to read and extend.

> **Note:** FUZR is an educational prototype. See [Limitations](#-limitations).

---

## ✨ Features

### Input Generation
- Predefined test inputs.
- Randomized test inputs.
- Configurable number of inputs.
- Reproducible generation through a random seed.
- Coverage of boundary lengths, special characters, malformed strings, and other edge cases.

### Process Fuzzing
- Executes local target binaries.
- Sends generated inputs through standard input.
- Monitors execution of each run.
- Detects recognized crash conditions.
- Detects execution timeouts.
- Records abnormal exit statuses and errors.

### HTTP Fuzzing
- Sends generated values to a selected GET query parameter.
- Configurable request count, timeout, and delay between requests.
- Records HTTP response statuses.
- Detects HTTP 5xx responses.
- Records request errors and timeouts.
- Intended for authorized local/private lab targets only.

### Reporting
- JSON and HTML report generation.
- Target and execution mode.
- Execution timestamps.
- Configuration metadata.
- Execution summaries.
- Individual test results.
- Preservation of inputs associated with crashes, timeouts, and HTTP server errors.

---

## 📁 Project Structure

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
│   └── test_generators.py
├── .gitignore
├── requirements.txt
└── README.md
```

---

## ⚙️ Installation

**1. Clone the repository**

```bash
git clone https://github.com/fxdcybr/FUZR.git
cd FUZR
```

**2. Create and activate a virtual environment**

Windows (PowerShell):

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

Kali Linux / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**3. Install dependencies**

```bash
python -m pip install -r requirements.txt
```

**4. Verify the CLI**

```bash
python -m fuzr.cli --help
```

---

## 🚀 Usage

### Process Mode

Runs a local executable repeatedly, feeding each generated input through standard input.

```bash
python -m fuzr.cli process --target ./targets/c/vulnerable --count 100 --timeout 2 --seed 42
```

| Argument | Required | Default | Description |
|---|:---:|:---:|---|
| `--target` | ✅ | — | Path to the executable to test |
| `--count` | | `100` | Number of generated test inputs |
| `--timeout` | | `2` | Timeout per execution, in seconds |
| `--seed` | | `42` | Random seed for reproducible generation |

### HTTP Mode

Sends generated values to one query parameter of an HTTP endpoint using GET requests.

```bash
python -m fuzr.cli http --url http://127.0.0.1:8000/ --param input --count 50 --timeout 3 --delay 0.2 --seed 42
```

| Argument | Required | Default | Description |
|---|:---:|:---:|---|
| `--url` | ✅ | — | Target HTTP endpoint |
| `--param` | ✅ | — | Query parameter to test |
| `--count` | | `50` | Number of generated test inputs |
| `--timeout` | | `3` | Request timeout, in seconds |
| `--delay` | | `0.2` | Delay between requests, in seconds |
| `--seed` | | `42` | Random seed for reproducible generation |

---

## 🛠️ Building the C Targets

The `targets/c/` directory contains three sample programs for exercising Process Mode:

| File | Purpose |
|---|---|
| `vulnerable.c` | Intentionally vulnerable C program |
| `fixed.c` | Corrected version demonstrating input-length validation |
| `crash_test.c` | Controlled crash-detection test fixture |

### Kali Linux / Linux

```bash
sudo apt install build-essential
make -C targets/c
```

### Windows (MinGW-w64)

Compile each target directly with GCC:

```powershell
gcc -Wall -Wextra -g -O0 .\targets\c\vulnerable.c -o .\targets\c\vulnerable.exe
gcc -Wall -Wextra -g -O0 .\targets\c\fixed.c -o .\targets\c\fixed.exe
gcc -Wall -Wextra -g -O0 .\targets\c\crash_test.c -o .\targets\c\crash_test.exe
```

> **Note:** AddressSanitizer is not configured for the current Windows MinGW-w64 build. Memory-error instrumentation is listed under [Future Improvements](#-future-improvements).

---

## 🌐 Local HTTP Testing

The repository includes a local HTTP test server for exercising HTTP Mode safely.

**1. Start the test server**

```bash
python targets/web/test_server.py
```

**2. In a second terminal, run FUZR against it**

```bash
python -m fuzr.cli http --url http://127.0.0.1:8000/ --param input --count 50 --timeout 3 --delay 0.2
```

The test server contains a **controlled HTTP 500 trigger** that exists only to verify FUZR's error-detection and reporting pipeline. It is a test fixture, not a real vulnerability.

---

## 🏷️ Result Classification

Every test result is assigned one of the following statuses:

| Status | Meaning |
|---|---|
| `ok` | Test completed successfully |
| `crash` | Recognized abnormal process termination or crash condition |
| `timeout` | Execution exceeded its configured time limit |
| `server_error` | HTTP server returned a 5xx response |
| `nonzero_exit` | Process exited with a non-zero status not classified as a crash |
| `request_error` | HTTP request encountered an error |

> ⚠️ **Important:** An HTTP 500 response, a timeout, or a process crash does **not** automatically prove an exploitable vulnerability. These results are anomalies that require manual investigation and reproduction.

---

## 📊 Reports

Each run produces a JSON report and an HTML report in `reports/`. Inputs associated with crashes, timeouts, and HTTP server errors are preserved in `crashes/`.

```text
reports/
crashes/
```

Both report formats include:

- Target and execution mode
- Execution timestamps
- Configuration metadata (for example count, timeout, seed, and delay)
- Execution summary
- Individual test results

Example report filenames (timestamp format is a placeholder):

```text
reports/fuzr_report_<timestamp>.json
reports/fuzr_report_<timestamp>.html
```

To view an HTML report, open it in any web browser, for example by double-clicking the file or running:

```bash
# Linux
xdg-open reports/fuzr_report_<timestamp>.html
```

```powershell
# Windows
start .\reports\fuzr_report_<timestamp>.html
```

---

## 🧪 Testing

Run the unit tests:

```bash
python -m unittest discover -s tests -v
```

The current unit tests (`tests/test_generators.py`) validate:

- Input count
- Deterministic generation
- Different seeds producing different inputs
- Handling of invalid input counts

In addition, controlled process and HTTP fixtures (`crash_test.c` and the local test server's HTTP 500 trigger) are used to validate the execution and reporting pipelines end to end.

---

## 🏗️ Architecture

```mermaid
flowchart TD
    CLI["CLI<br/>fuzr/cli.py"] --> GEN["Input Generator<br/>core/generators.py"]
    GEN --> EXEC{"Execution Layer<br/>core/runner.py"}
    EXEC --> PROC["Process Runner"]
    EXEC --> HTTP["HTTP Runner"]
    PROC --> ANALYSIS["Result Analysis<br/>core/results.py"]
    HTTP --> ANALYSIS
    ANALYSIS --> REPORT["JSON and HTML<br/>Report Generation"]
    REPORT --> PRESERVE["Crash / Anomaly<br/>Input Preservation"]
```

### Modules

| Module | Responsibility |
|---|---|
| `fuzr/cli.py` | Command-line interface and orchestration |
| `fuzr/core/generators.py` | Test-input generation |
| `fuzr/core/runner.py` | Process and HTTP execution |
| `fuzr/core/results.py` | Result classification, summaries, and report generation |

---

## ⚠️ Limitations

FUZR is an educational prototype. It is not a replacement for professional fuzzing frameworks or vulnerability scanners.

- HTTP mode supports GET requests and a single selected query parameter only.
- No automatic crawling or endpoint discovery.
- No authentication workflow.
- No automatic exploit generation.
- No guaranteed memory-corruption detection without suitable instrumentation.
- Findings require manual investigation and reproduction.

---

## 🔮 Future Improvements

The following items are **not implemented**. They are possible directions for future development:

- [ ] AddressSanitizer-based memory error detection
- [ ] Additional mutation strategies
- [ ] POST request support
- [ ] Request body fuzzing
- [ ] Crash reproduction and input minimization
- [ ] Improved vulnerability classification
- [ ] More detailed crash analysis
- [ ] Enhanced report visualization

---

## 🔒 Responsible Use

FUZR is intended for testing software you own or have explicit permission to test. HTTP mode should be pointed only at authorized local or private lab targets. Do not use FUZR against systems you do not control or lack authorization to test.
