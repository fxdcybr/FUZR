# FUZR — HTTP/HTTPS Application Fuzzing Framework

<p align="center"><strong>FIND. FUZZ. FIX.</strong></p>

FUZR is an interactive, terminal-based HTTP input fuzzing framework for controlled robustness testing of web applications. It generates reproducible malformed, boundary-length, unusual-character, Unicode, and randomized inputs; sends them to one selected parameter; analyses the resulting HTTP responses; and produces a PDF report.

FUZR is **application-independent**. It is not built specifically for Mutillidae, OWASP BWA, DVWA, Juice Shop, or any single web application. It can test an HTTP/HTTPS endpoint when the endpoint, request method, parameter, and required preserved fields are known and the operator is authorised to test it.

## Features

- Interactive terminal menu; no command-line arguments required for normal use.
- HTTP and HTTPS endpoint support.
- GET query parameter fuzzing.
- POST `application/x-www-form-urlencoded` field fuzzing.
- POST JSON top-level property fuzzing.
- Preserves additional query/form/JSON fields supplied in the CLI workflow.
- Fixed test corpus plus seeded random inputs for repeatability.
- Configurable request count, timeout, inter-request delay, maximum input length, and random seed.
- Baseline response comparison for response-size and response-time anomalies, with echoed-input bytes excluded from the size comparison.
- Input reflection detection for inputs of four or more characters, including common literal, HTML-escaped, JSON-escaped, and URL-encoded forms.
- Response-body signature detection for common database, application, template, parser, file-system, LDAP, debug-page, and configuration-disclosure messages.
- HTTP status classification, timeout/request-error handling, response length, elapsed time, and response hashing.
- Formatted multi-page PDF reports and report history in the interactive menu.
- Basic target validation restricts resolved addresses to loopback, private, or link-local ranges.

## Detection coverage

FUZR looks for recognisable response evidence in these categories:

| Category | Examples of response evidence |
|---|---|
| SQL/database syntax | MySQL, PostgreSQL, SQLite, SQL Server, Oracle, DB2 error formats and SQLSTATE messages |
| Other database errors | MongoDB, Redis, Cassandra, and Elasticsearch exception markers |
| Stack traces | Python tracebacks, Java/.NET frames, Node-style frames, Ruby traces, Go goroutine traces, Rust panic traces, and PHP trace lines |
| Application exceptions | Common Python, Java, .NET, JavaScript, PHP, and runtime exception names |
| Template engines | Jinja, Twig, Smarty, FreeMarker, Velocity, Pebble, and Thymeleaf error markers |
| Parser/serialization | JSON, XML, YAML, and related parser error messages |
| File-system errors | File-not-found, access-denied, and failed-include/open messages |
| LDAP/directory services | LDAP result/error names and Java naming/directory exceptions |
| Debug-page disclosure | Common development/debug page markers such as Werkzeug, Django DEBUG, Laravel Ignition, Symfony, ASP.NET, and Spring Boot error pages |
| Configuration disclosure | Recognisable private-key headers and selected environment/secret configuration assignments |

These are heuristic signatures, not a complete catalogue of application errors. Custom error pages, localisation, sanitisation, generic HTTP 500 pages, hidden server-side logs, and framework-specific response formats can prevent detection. A detected signature is evidence exposed in the HTTP response; it does not, by itself, prove a vulnerability. Likewise, no finding does not prove that an application is secure.

### Other response indicators

- **Input reflection:** reports when the exact fuzz input (minimum length four) appears in the response body. Reflection alone does not establish XSS.
- **Response-length anomaly:** compares the response body with the baseline using the greater of 100 bytes or 20% of baseline length as the threshold. Before comparison, FUZR removes recognised copies of the current test input from a temporary comparison copy of the response. It recognises literal, common HTML-escaped, JSON-escaped, and URL-encoded forms. This avoids treating an application that simply echoes a long input as a size anomaly. The original response length remains unchanged in the PDF Bytes column, while the evidence column reports the echo-adjusted delta and the number of echoed bytes excluded. Unrelated response growth remains eligible for anomaly detection.
- **Timing anomaly:** flags responses whose duration is at least the greater of three times the baseline duration or one second longer than the baseline. Network jitter and server load can cause false positives.
- **HTTP status and request outcomes:** records normal 2xx/3xx responses, 4xx client errors, 5xx server errors, 408/429 warnings, timeouts, and other request errors.

## Supported request formats

| Mode | What is fuzzed | What can be preserved |
|---|---|---|
| GET query | One query-string parameter | Other query parameters supplied in the CLI |
| POST form | One form field | Other form fields supplied in the CLI |
| POST JSON | One top-level JSON property | Other top-level JSON properties supplied in the CLI |

FUZR does not currently provide crawling, browser automation, automatic login/session workflows, multipart upload fuzzing, GraphQL or WebSocket testing, custom header configuration, or process/binary fuzzing.

## Safety and target restrictions

- Use FUZR only against systems you own or have explicit permission to test.
- The interactive workflow requires the operator to confirm ownership or authorisation.
- The URL validator permits HTTP/HTTPS targets that resolve only to loopback, private, or link-local addresses. This is a basic safeguard, not a replacement for network isolation or written authorisation.
- Defaults are conservative: 50 fuzz requests, 5-second timeout, 0.5-second delay, 1,024-character maximum input, and seed 42.
- Supported CLI limits: 1–5,000 fuzz requests, 1–60-second timeout, 0.1–30-second delay, and 1–4,096-character maximum input.
- Redirects are not followed automatically.
- FUZR is not a load-testing or denial-of-service tool. Stop testing if the target becomes unstable.
- Use dummy data. Do not put real passwords, session cookies, API keys, or other secrets into requests or reports.

## Installation

### Windows PowerShell

```powershell
cd FUZR
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

### Kali Linux / Linux

```bash
cd FUZR
sudo apt update
sudo apt install python3 python3-venv -y
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Run FUZR

With the virtual environment activated:

```bash
python -m fuzr
```

The menu offers:

1. Start HTTP/HTTPS Fuzzing
2. View Previous PDF Reports
3. Configure Testing Settings
4. About FUZR
0. Exit

The fuzzing workflow asks for the target URL, request type, parameter/field name, optional preserved fields, authorisation confirmation, request count, timeout, delay, and maximum generated input length. It does not ask the operator to type each individual fuzz input; inputs are generated by `fuzr/core/generators.py`.

## Validate the detection engine locally

The repository includes `test_server.py`, a loopback-only fixture server. It returns simulated HTTP error bodies for known `TRIGGER_*` values so the response analyser can be tested without relying on a third-party application. These messages are synthetic and do not execute SQL, access files, query LDAP, or demonstrate real vulnerabilities.

**Terminal 1 — start the fixture server:**

```powershell
python test_server.py
```

or on Linux/Kali:

```bash
python3 test_server.py
```

The server listens on `http://127.0.0.1:8888/`.

**Terminal 2 — run FUZR:**

```powershell
python -m fuzr
```

Select GET query mode, use parameter name `username`, preserve no other fields, confirm authorisation, and use at least 30 requests. The default generated corpus includes fixture cases for SQL errors, application exceptions, stack traces, template errors, parser errors, file-system errors, LDAP errors, and debug disclosures. The fixtures are only recognised by this local test server; other applications simply receive them as ordinary input values.

## Reports

Each completed run creates one PDF in `reports/`. The PDF includes:

- Target and run configuration.
- Summary metrics for HTTP outcomes, timeouts, and request errors.
- A category-by-category detector summary.
- Individual test inputs and response status/size/time.
- Detected response evidence, including signature categories, raw response deltas, echo-adjusted size differences, and echoed bytes excluded from comparison.
- Interpretation and limitations notes.

The interactive report-history menu opens previous PDF files. Generated PDFs are local artefacts and should be reviewed before sharing because they can contain target URLs and test input values.

## Project structure

```text
FUZR/
├── assets/
│   └── fuzr_logo.png
├── fuzr/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   └── core/
│       ├── __init__.py
│       ├── generators.py
│       ├── runner.py
│       └── results.py
├── reports/
├── tests/
│   ├── test_generators.py
│   └── test_runner.py
├── test_server.py
├── requirements.txt
└── README.md
```

## Run the test suite

```bash
python -m unittest discover -s tests -v
```

The tests cover input generation, reproducibility, input bounds, database/framework error signatures, false-positive resistance for generic error text, literal/HTML/JSON reflection normalization, residual response-size anomaly detection, timing analysis, GET/POST form/POST JSON request construction, timeout and baseline-error handling, status classification, report summaries, and PDF generation.

## Limitations

FUZR analyses the response visible to its HTTP client. It cannot inspect application source code, server logs, database logs, memory, execution paths, or code coverage. It does not verify exploitability or automatically confirm root cause. Error signatures can be missed or falsely matched depending on the response format. Timing and response-size differences can result from ordinary application behaviour or network conditions. Use server-side telemetry and manual reproduction to validate important findings.

## Responsible use

FUZR is an educational application-testing framework. Use it only on systems you own or are explicitly authorised to assess, follow the applicable rules of engagement, isolate intentionally vulnerable labs, and use conservative settings.
