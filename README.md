
# FUZR — HTTP Application Fuzzing Framework

<p align="center">
  <img src="assets/fuzr_logo.png" alt="FUZR Logo" width="420">
</p>

<p align="center">
  <strong>FIND. FUZZ. FIX.</strong>
  <br>
  An Interactive HTTP/HTTPS Application Fuzzing Framework
</p>

---

## Overview

FUZR is a lightweight, interactive Python-based application fuzzing framework designed to examine how web applications handle unexpected, malformed, oversized, randomized, and boundary-based input.

It sends automatically generated inputs to selected HTTP/HTTPS application parameters, monitors the resulting responses, classifies observed behavior, and generates structured PDF reports.

FUZR was developed as an educational cybersecurity project with a focus on web application input handling, controlled fuzzing, and automated response analysis.

The framework is intended for authorized testing environments, including OWASP Broken Web Applications (BWA), Mutillidae, Metasploitable web services, and other locally hosted or explicitly authorized HTTP/HTTPS endpoints.

## Features

- **Interactive Terminal Interface:** Menu-driven interface for configuring and executing fuzzing sessions.
- **HTTP and HTTPS Support:** Tests authorized HTTP and HTTPS endpoints.
- **Multiple Request Types:** Supports GET query parameters, POST form fields, and POST JSON fields.
- **Automated Input Generation:** Generates empty, randomized, malformed, oversized, special-character, and boundary-length inputs.
- **Configurable Testing:** Configure request count, timeout, request delay, maximum input length, and random seed.
- **Response Monitoring:** Records HTTP status codes, response sizes, response times, and request errors.
- **Result Classification:** Categorizes successful responses, client errors, server errors, warnings, timeouts, and other request errors.
- **PDF Reporting:** Generates formatted A4 PDF reports using ReportLab.
- **Custom PDF Branding:** Includes the FUZR logo, structured tables, page borders, and page numbering.
- **Report History:** Lists and opens previously generated PDF reports through the interactive interface.
- **Target Validation:** Restricts resolved target addresses to private, loopback, or link-local IP ranges.

## Project Scope

FUZR focuses specifically on HTTP-based application fuzzing.

Its current functionality includes:

- HTTP GET query parameter fuzzing.
- HTTP POST form field fuzzing.
- HTTP POST JSON field fuzzing.
- HTTP and HTTPS endpoint support.
- Automated input generation.
- HTTP response monitoring.
- Response classification.
- PDF report generation.

FUZR is not intended to be a complete vulnerability scanner, penetration testing suite, load-testing utility, or automated exploitation framework.

## How FUZR Works

A typical fuzzing session follows this workflow:

1. **Target Selection:** The user enters an authorized HTTP/HTTPS endpoint.
2. **Request Configuration:** The user selects GET, POST form, or POST JSON.
3. **Parameter Selection:** The user identifies the parameter or field to fuzz.
4. **Input Generation:** FUZR generates inputs according to the selected configuration.
5. **Request Execution:** Generated inputs are sent to the target.
6. **Response Monitoring:** FUZR records HTTP responses, response sizes, execution times, and request errors.
7. **Result Classification:** Responses are categorized for easier analysis.
8. **PDF Report Generation:** FUZR produces a report containing the testing configuration, execution summary, and individual request results.

## Supported Testing Types

| Testing Type | Description |
|---|---|
| HTTP GET | Fuzzes URL query parameters. |
| HTTP POST Form | Fuzzes form-encoded POST fields. |
| HTTP POST JSON | Fuzzes JSON POST fields. |
| HTTPS | Supports encrypted HTTP connections through Python Requests. |

### Input Generation

FUZR generates different types of inputs to observe how an application handles unexpected data.

Examples include:

- Empty values.
- Randomized strings.
- Oversized inputs.
- Special characters.
- Malformed strings.
- Unexpected input combinations.
- Boundary-length inputs.

The number and maximum length of generated inputs can be configured by the user.

## Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python 3 |
| HTTP Request Handling | Requests |
| PDF Report Generation | ReportLab |
| Terminal Interface | Python CLI |
| Automated Testing | Python unittest |

## Project Structure

```text
FUZR/
│
├── assets/
│   └── fuzr_logo.png
│
├── fuzr/
│   ├── __init__.py
│   ├── __main__.py
│   ├── cli.py
│   │
│   └── core/
│       ├── __init__.py
│       ├── generators.py
│       ├── runner.py
│       └── results.py
│
├── reports/
│   └── .gitkeep
│
├── tests/
│   ├── test_generators.py
│   └── test_runner.py
│
├── test_server.py
├── .gitignore
├── requirements.txt
└── README.md
```

### Core Modules

| File | Responsibility |
|---|---|
| `fuzr/cli.py` | Interactive terminal interface and fuzzing configuration. |
| `fuzr/core/generators.py` | Generates fuzzing inputs. |
| `fuzr/core/runner.py` | Validates target URLs, executes HTTP requests, and collects responses. |
| `fuzr/core/results.py` | Calculates execution summaries and generates PDF reports. |
| `fuzr/__main__.py` | Enables execution through `python -m fuzr`. |
| `assets/fuzr_logo.png` | Logo displayed at the beginning of generated PDF reports. |
| `test_server.py` | Local test server used for controlled development and testing. |
| `tests/` | Automated unit tests for the framework. |
| `reports/` | Stores generated PDF reports locally. |

## Requirements

- Python 3.10 or later.
- pip.
- Requests.
- ReportLab.
- An authorized HTTP/HTTPS testing endpoint.
- A virtual environment (recommended).

Dependencies are listed in `requirements.txt`.

## Installation

### 1. Clone the Repository

```bash
git clone https://github.com/fxdcybr/FUZR.git
cd FUZR
```

### 2. Create a Virtual Environment

**Windows PowerShell:**

```powershell
python -m venv .venv
```

**Linux:**

```bash
python3 -m venv .venv
```

### 3. Activate the Virtual Environment

**Windows PowerShell:**

```powershell
.venv\Scripts\Activate.ps1
```

**Linux:**

```bash
source .venv/bin/activate
```

### 4. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

## Running FUZR

Run the following command from the project root directory:

```bash
python -m fuzr
```

The interactive terminal interface provides these options:

```text
[1] Start HTTP/HTTPS Fuzzing
[2] View Previous PDF Reports
[3] Configure Testing Settings
[4] About FUZR
[0] Exit
```

Select an option to navigate through the framework.

## Starting a Fuzzing Session

When starting a fuzzing session, FUZR guides the user through the following steps:

1. Enter the target URL.
2. Select the request type.
3. Enter the parameter or field to fuzz.
4. Specify additional fields that should be preserved, if required.
5. Confirm that the target is owned by the user or that explicit testing permission has been obtained.
6. Configure the fuzzing parameters.
7. Execute the fuzzing session.
8. Review the execution summary and generated PDF report.

### Testing Configuration

| Parameter | Default | Allowed Range |
|---|---:|---|
| Request Count | 50 | 1–5000 |
| Timeout | 5 seconds | 1–60 seconds |
| Request Delay | 0.5 seconds | 0.1–30 seconds |
| Maximum Input Length | 1024 characters | 1–4096 characters |
| Random Seed | 42 | 0–2147483647 |

The random seed allows generated inputs to be reproduced when the same configuration and generator implementation are used.

## Understanding the Results

FUZR classifies HTTP responses and request failures into the following categories:

| Classification | Meaning |
|---|---|
| `ok` | HTTP response status between 200 and 399. |
| `warning` | HTTP 408 or 429 response. |
| `client_error` | HTTP 4xx response other than 408 and 429. |
| `server_error` | HTTP 5xx response. |
| `unexpected_status` | Other HTTP status codes. |
| `timeout` | Request exceeded the configured timeout. |
| `request_error` | Another request-related failure occurred. |

An HTTP 500 response, timeout, or unusual response does not automatically prove a vulnerability. Results require manual investigation and validation in the context of the target application.

## PDF Reporting

FUZR generates a PDF report after each completed fuzzing session.

Reports are stored in the `reports/` directory.

Each report contains:

- FUZR logo and report identification.
- Target URL and testing mode.
- Report generation timestamp.
- Testing configuration.
- Execution summary.
- Total number of requests.
- Successful responses.
- Client and server errors.
- Warnings and timeouts.
- Individual request results.
- Tested input values.
- HTTP response codes.
- Response sizes.
- Request execution times.
- Request error details.
- Analyst notes and validation disclaimer.

### PDF Report Design

Generated reports use:

- A4 page size.
- FUZR logo centered at the beginning of the report.
- Times New Roman typography where available.
- 12 pt normal body text.
- 14–16 pt section headings.
- Navy and cyan styling.
- Page borders and page numbering.
- Structured tables for request results.

ReportLab's built-in Times fonts are used as a fallback if Times New Roman is unavailable.

Long input values and error messages may be shortened in the PDF to preserve table layout. This affects report presentation only; it does not change the inputs sent during fuzzing.

### Accessing Previous Reports

Select the following option from the main menu:

```text
[2] View Previous PDF Reports
```

FUZR lists previously generated PDF reports and allows the user to open a selected report using the system's default PDF viewer.

## Testing the Framework

FUZR includes automated unit tests for its core functionality.

Run the tests using:

```bash
python -m unittest discover -s tests -v
```

The test suite covers:

- Input generation.
- Random seed reproducibility.
- Input count validation.
- Maximum input length validation.
- HTTP request execution.
- GET and POST request handling.
- Request error classification.
- Execution summary generation.

The unit tests validate the framework's internal functionality. They are separate from live testing against intentionally vulnerable applications.

### Local Test Server

A local test server is included in the repository for controlled development testing.

Run it from the project root:

```bash
python test_server.py
```

The server is intended for local testing only. It is not a production web application or a substitute for testing against a deliberately vulnerable lab.

## Security Considerations and Limitations

FUZR is intended for authorized security testing in controlled environments.

Current limitations include:

- No automatic endpoint crawling or discovery.
- No browser-based GUI testing.
- No automated login or authentication workflows.
- No dedicated cookie or session management workflow.
- No custom authentication header configuration.
- No multipart file-upload fuzzing.
- No GraphQL or WebSocket fuzzing.
- No automatic exploitation.
- No automatic remote crash confirmation.
- No code coverage-guided fuzzing.
- No automatic vulnerability verification.

HTTPS uses Python Requests' default TLS certificate verification. Self-signed certificates are not automatically trusted unless their issuing certificate is configured in the environment.

FUZR validates target URLs and restricts resolved target addresses to private, loopback, or link-local IP ranges. This is a basic safeguard, not a replacement for network isolation or authorization.

## Responsible Use

Only use FUZR against systems you own or have explicit permission to test.

- Obtain authorization before testing.
- Use isolated lab environments whenever possible.
- Use dummy accounts and test data.
- Start with conservative request counts and delays.
- Avoid testing production systems without an approved testing plan.
- Stop testing if the target application becomes unstable.
- Review unusual responses manually.

FUZR is not designed for stress testing or denial-of-service activity.

## Future Improvements

Potential future improvements include:

- Additional payload generation strategies.
- More detailed response anomaly detection.
- Improved PDF report visualization.
- Additional HTTP request configuration options.
- Enhanced result analysis.
- Expanded automated test coverage.

These are potential improvements and are not necessarily implemented in the current version.

## Disclaimer

FUZR is an educational cybersecurity project developed for learning, experimentation, and authorized application security testing.

The developer is not responsible for misuse of this framework or damage caused by unauthorized testing.

Use FUZR responsibly and only against systems you own or have permission to assess.

## Author

**Fahad Hamid**

Cybersecurity Student | Application Security & Fuzzing

GitHub: [@fxdcybr](https://github.com/fxdcybr)

## License

Refer to the repository for licensing information.
