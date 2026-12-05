# FUZR
**Automated Fuzzing & Crash Analysis Framework**

FUZR is a small, educational fuzzing framework for controlled testing of:
1. A local C program (process mode).
2. A specific HTTP endpoint in a deliberately vulnerable local lab such as OWASP Broken Web Applications (HTTP mode).

The project is intentionally kept small enough for one person to understand and defend.

## Scope and safety
- Only test software you own or have explicit permission to assess.
- Keep OWASP BWA on an isolated host-only/internal lab network.
- Start with one selected endpoint and one parameter. Do not crawl or indiscriminately fuzz the whole BWA VM.
- An HTTP 5xx response or timeout is an anomaly, not proof of a vulnerability.
- FUZR is an educational prototype, not a replacement for professional fuzzers or scanners.

## Requirements
- Python 3.10+
- `requests` (for HTTP mode)
- GCC (for the C target)
- GDB (optional, for manual crash investigation)

Install Python dependencies:
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# Kali/Linux:
source .venv/bin/activate
python -m pip install -r requirements.txt
```

## Build the local C targets
From the repository root:
```bash
make -C targets/c
```
This builds `targets/c/vulnerable` and `targets/c/fixed` on Linux/Kali.
On Windows, use a GCC toolchain such as MinGW and compile manually; the HTTP mode and Python tests are platform-independent.

## Run process fuzzing (Kali/Linux)
```bash
python -m fuzr.cli process --target ./targets/c/vulnerable --iterations 100
python -m fuzr.cli process --target ./targets/c/fixed --iterations 100
```
FUZR saves a JSON report under `reports/`. The vulnerable target may or may not crash on every machine/build; use the report and reproduce any flagged input.

## Run HTTP fuzzing against OWASP BWA
1. Start OWASP BWA in an isolated host-only/internal virtual network.
2. Identify one application endpoint and one input parameter that you are authorized to test.
3. Confirm the endpoint works normally in a browser first.
4. Run a low-volume test against that exact endpoint:
```bash
python -m fuzr.cli http --url "http://BWA-IP/path/to/endpoint" --param "q" --iterations 20 --delay 0.5
```
Replace the example URL and parameter with the real endpoint and parameter you selected. FUZR sends GET requests with generated values for that parameter. It records HTTP status codes, timeouts and request errors. It does not authenticate, crawl, bypass controls, or exploit the target.

## Tests
```bash
python -m unittest discover -s tests -v
```

## Fixed project structure
The directory layout in this ZIP is the agreed project layout. Add implementation inside these files; do not rename or reorganize folders during the sprint.
