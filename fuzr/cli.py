
"""Interactive terminal interface for FUZR."""

import json
import os
import platform
import subprocess
import sys
import time

from fuzr import __version__
from fuzr.core.generators import generate_inputs
from fuzr.core.results import list_reports, save_report
from fuzr.core.runner import run_http, validate_target_url


C = "\033[96m"
P = "\033[95m"
R = "\033[91m"
G = "\033[92m"
Y = "\033[93m"
W = "\033[97m"
D = "\033[90m"
RESET = "\033[0m"

BANNER = r"""
███████╗██╗   ██╗███████╗██████╗
██╔════╝██║   ██║╚══███╔╝██╔══██╗
█████╗  ██║   ██║  ███╔╝ ██████╔╝
██╔══╝  ██║   ██║ ███╔╝  ██╔══██╗
██║     ╚██████╔╝███████╗██║  ██║
╚═╝      ╚═════╝ ╚══════╝╚═╝  ╚═╝
"""

SETTINGS = {
    "count": 50,
    "timeout": 5.0,
    "delay": 0.5,
    "max_length": 1024,
    "seed": 42,
}


def color(text, code):
    if os.environ.get("NO_COLOR") or not sys.stdout.isatty():
        return str(text)
    return f"{code}{text}{RESET}"


def clear_screen():
    os.system("cls" if os.name == "nt" else "clear")


def banner():
    """Display the terminal banner without centering it."""

    print(color("═" * 70, P))
    print(color(BANNER, C))
    print(color("APPLICATION FUZZING FRAMEWORK", P))
    print(color("[ FIND. FUZZ. FIX. ]", C))
    print(color(f"Version {__version__}", D))
    print(color("═" * 70, P))


def pause():
    input(color("\nPress Enter to return to the main menu...", P))


def main_menu():
    """Display a left-aligned interactive menu."""

    print(color("MAIN MENU", W))
    print(color("═" * 70, C))
    print(color("[1]  Start HTTP/HTTPS Fuzzing", C))
    print(color("[2]  View Previous PDF Reports", C))
    print(color("[3]  Configure Testing Settings", C))
    print(color("[4]  About FUZR", C))
    print(color("[0]  Exit", R))
    print(color("═" * 70, C))

    return input(color("FUZR > ", P)).strip()


def ask_int(label, default, minimum, maximum):
    raw = input(f"{label} [{default}]: ").strip()

    try:
        value = default if not raw else int(raw)
    except ValueError:
        raise ValueError("Please enter a valid whole number.")

    if not minimum <= value <= maximum:
        raise ValueError(
            f"Value must be between {minimum} and {maximum}."
        )

    return value


def ask_float(label, default, minimum, maximum):
    raw = input(f"{label} [{default}]: ").strip()

    try:
        value = default if not raw else float(raw)
    except ValueError:
        raise ValueError("Please enter a valid number.")

    if not minimum <= value <= maximum:
        raise ValueError(
            f"Value must be between {minimum} and {maximum}."
        )

    return value


def parse_pairs(raw):
    values = {}

    if not raw.strip():
        return values

    for pair in raw.split("&"):
        if "=" not in pair:
            raise ValueError(
                "Use key=value pairs separated by &."
            )

        key, value = pair.split("=", 1)

        if not key.strip() or key in values:
            raise ValueError(
                "Parameter names must be non-empty and unique."
            )

        values[key] = value

    return values


def show_summary(summary):
    print("\n" + color("═" * 48, P))
    print(color("FUZZING RESULTS", C))
    print(color("═" * 48, P))

    labels = [
        ("total", "Total requests"),
        ("passed", "2xx/3xx responses"),
        ("client_errors", "HTTP 4xx responses"),
        ("server_errors", "HTTP 5xx responses"),
        ("timeouts", "Timeouts"),
        ("warnings", "Rate-limit / 408 warnings"),
        ("other_errors", "Other request errors"),
    ]

    for key, label in labels:
        value = summary.get(key, 0)

        shade = G if key == "passed" else (
            R if value and key in {
                "server_errors",
                "timeouts",
                "other_errors",
            } else W
        )

        print(f"{label:<30} {color(value, shade)}")

    print(color("═" * 48, P))


def run_fuzzing():
    print(color("\nHTTP/HTTPS APPLICATION FUZZING", C))
    print("Supported modes: GET query, POST form, POST JSON\n")

    url = input(
        "Target URL (http:// or https://): "
    ).strip()

    validate_target_url(url)

    print("\n[1] GET query parameter")
    print("[2] POST form field")
    print("[3] POST JSON field")

    choice = input("Request type [1]: ").strip() or "1"

    if choice not in {"1", "2", "3"}:
        raise ValueError("Select 1, 2, or 3.")

    method = "GET" if choice == "1" else "POST"

    body_mode = (
        "query" if choice == "1"
        else "form" if choice == "2"
        else "json"
    )

    parameter = input(
        "Parameter/JSON field to fuzz: "
    ).strip()

    if not parameter:
        raise ValueError("A parameter name is required.")

    if body_mode == "json":
        raw = input(
            'Other JSON fields as an object '
            '(example: {"page":"login"}) [{}]: '
        ).strip() or "{}"

        base_data = json.loads(raw)

        if not isinstance(base_data, dict):
            raise ValueError(
                "JSON template must be an object."
            )
    else:
        raw = input(
            "Other parameters to preserve "
            "(key=value&key2=value2) [none]: "
        )

        base_data = parse_pairs(raw)

    if parameter in base_data:
        raise ValueError(
            "The fuzzed parameter cannot also be a preserved parameter."
        )

    print("\nFUZR sends controlled malformed and boundary inputs.")
    print("The default request rate is conservative.")
    print("FUZR is not a load-testing tool.")

    confirmation = input(
        color(
            "Confirm you own this target or have explicit permission? [y/N]: ",
            Y,
        )
    ).strip().lower()

    if confirmation != "y":
        print(
            color(
                "[!] Authorization not confirmed. Test cancelled.",
                R,
            )
        )
        return

    count = ask_int(
        "Number of requests",
        SETTINGS["count"],
        1,
        5000,
    )

    timeout = ask_float(
        "Request timeout (seconds)",
        SETTINGS["timeout"],
        1,
        60,
    )

    delay = ask_float(
        "Delay between requests (seconds)",
        SETTINGS["delay"],
        0.1,
        30,
    )

    max_length = ask_int(
        "Maximum generated input length",
        SETTINGS["max_length"],
        1,
        4096,
    )

    inputs = generate_inputs(
        count,
        SETTINGS["seed"],
        max_length,
    )

    print(color("\n[+] Starting authorized fuzzing run...", G))
    print(f"[*] Target: {url}")
    print(f"[*] Method: {method}")
    print(f"[*] Parameter: {parameter}")
    print(f"[*] Payloads: {len(inputs)}")

    results = run_http(
        url=url,
        parameter=parameter,
        inputs=inputs,
        method=method,
        body_mode=body_mode,
        base_data=base_data,
        timeout=timeout,
        delay=delay,
    )

    mode = f"http_{method.lower()}_{body_mode}"

    metadata = {
        "method": method,
        "body_mode": body_mode,
        "parameter": parameter,
        "preserved_fields": list(base_data.keys()),
        "input_count": count,
        "timeout_seconds": timeout,
        "request_delay_seconds": delay,
        "maximum_input_length": max_length,
        "random_seed": SETTINGS["seed"],
        "authorization_confirmed": True,
    }

    report_path, summary = save_report(
        mode,
        url,
        results,
        metadata,
    )

    show_summary(summary)

    print(
        color(
            f"\n[+] PDF report generated: {report_path}",
            G,
        )
    )

    print(
        color(
            "\n[!] Review findings manually. "
            "HTTP errors do not automatically prove vulnerabilities.",
            Y,
        )
    )


def view_reports():
    reports = list_reports()

    print(color("\nPREVIOUS PDF REPORTS", C))

    if not reports:
        print("No PDF reports have been generated yet.")
        return

    for index, path in enumerate(reports, 1):
        print(f"[{index}] {path.name}")

    print("[0] Return")

    choice = input(
        "Select a report to open: "
    ).strip()

    if choice == "0" or not choice:
        return

    if not choice.isdigit() or not 1 <= int(choice) <= len(reports):
        print(color("Invalid selection.", R))
        return

    path = reports[int(choice) - 1].resolve()

    try:
        if os.name == "nt":
            os.startfile(str(path))
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(
                ["xdg-open", str(path)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        print(color(f"[+] Opening {path}", G))

    except OSError as exc:
        print(
            color(
                f"Could not open report automatically: {exc}",
                Y,
            )
        )
        print(path)


def settings_menu():
    print(color("\nTESTING SETTINGS", C))
    print("Press Enter to retain the current value.")

    SETTINGS["count"] = ask_int(
        "Default request count",
        SETTINGS["count"],
        1,
        5000,
    )

    SETTINGS["timeout"] = ask_float(
        "Default timeout",
        SETTINGS["timeout"],
        1,
        60,
    )

    SETTINGS["delay"] = ask_float(
        "Default delay",
        SETTINGS["delay"],
        0.1,
        30,
    )

    SETTINGS["max_length"] = ask_int(
        "Default maximum input length",
        SETTINGS["max_length"],
        1,
        4096,
    )

    SETTINGS["seed"] = ask_int(
        "Random seed",
        SETTINGS["seed"],
        0,
        2147483647,
    )

    print(color("[+] Settings updated for this session.", G))


def about():
    print(color("\nABOUT FUZR", C))
    print(
        "FUZR is an application-independent HTTP input fuzzing framework."
    )
    print(
        "It tests authorized web endpoints using GET, POST form, and POST JSON."
    )
    print("It supports HTTP and HTTPS endpoints.")
    print(
        "It records status codes, response sizes, elapsed time, and request errors."
    )
    print(
        "FUZR generates PDF reports for completed fuzzing sessions."
    )
    print(
        "It is not a vulnerability scanner, exploit framework, or load-testing tool."
    )
    print(
        "Use only against systems you own or have explicit permission to test."
    )
    print(
        "Targets must resolve to local/private lab addresses."
    )


def main():
    try:
        first = True

        while True:
            clear_screen()
            banner()

            if first:
                print(
                    color(
                        "[+] FUZR initialized. Ready for authorized testing.\n",
                        G,
                    )
                )
                first = False
            else:
                print(color("[+] Ready.\n", G))

            choice = main_menu()

            try:
                if choice == "1":
                    run_fuzzing()
                    pause()

                elif choice == "2":
                    view_reports()
                    pause()

                elif choice == "3":
                    settings_menu()
                    pause()

                elif choice == "4":
                    about()
                    pause()

                elif choice == "0":
                    print(
                        color(
                            "\nThank you for using FUZR. Test responsibly.\n",
                            P,
                        )
                    )
                    return 0

                else:
                    print(color("Invalid option.", R))
                    time.sleep(1)

            except (
                ValueError,
                OSError,
                json.JSONDecodeError,
            ) as exc:
                print(color(f"\n[!] {exc}", R))
                pause()

    except (KeyboardInterrupt, EOFError):
        print(color("\n[!] FUZR closed.", Y))
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
