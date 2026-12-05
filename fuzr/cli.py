import argparse
import sys

from fuzr.core.generators import generate_inputs
from fuzr.core.results import save_report
from fuzr.core.runner import run_http, run_process


def build_parser():
    parser = argparse.ArgumentParser(
        prog="fuzr",
        description="FUZR - Automated Fuzzing and Crash Analysis Framework",
    )

    subparsers = parser.add_subparsers(dest="mode", required=True)

    process_parser = subparsers.add_parser(
        "process",
        help="Fuzz a local executable.",
    )
    process_parser.add_argument(
        "--target",
        required=True,
        help="Path to the target executable.",
    )
    process_parser.add_argument(
        "--count",
        type=int,
        default=100,
        help="Number of fuzzing inputs (default: 100).",
    )
    process_parser.add_argument(
        "--timeout",
        type=float,
        default=2.0,
        help="Timeout per execution in seconds (default: 2).",
    )
    process_parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random generator seed (default: 42).",
    )

    http_parser = subparsers.add_parser(
        "http",
        help="Fuzz one parameter on an authorized lab endpoint.",
    )
    http_parser.add_argument(
        "--url",
        required=True,
        help="Full URL of the lab endpoint.",
    )
    http_parser.add_argument(
        "--param",
        required=True,
        help="Single query parameter to test.",
    )
    http_parser.add_argument(
        "--count",
        type=int,
        default=50,
        help="Number of HTTP test inputs (default: 50).",
    )
    http_parser.add_argument(
        "--timeout",
        type=float,
        default=3.0,
        help="HTTP timeout in seconds (default: 3).",
    )
    http_parser.add_argument(
        "--delay",
        type=float,
        default=0.2,
        help="Delay between requests in seconds (default: 0.2).",
    )
    http_parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random generator seed (default: 42).",
    )

    return parser


def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        inputs = generate_inputs(args.count, args.seed)

        if args.mode == "process":
            print(f"[*] FUZR process mode: {args.target}")
            results = run_process(args.target, inputs, args.timeout)
            target = args.target

        else:
            print(f"[*] FUZR HTTP mode: {args.url}")
            print(f"[*] Testing parameter: {args.param}")
            results = run_http(
                args.url,
                args.param,
                inputs,
                args.timeout,
                args.delay,
            )
            target = args.url

        report_path, summary = save_report(args.mode, target, results)

        print("\n========== FUZR RESULTS ==========")
        print(f"Total test cases : {summary['total']}")
        print(f"Passed           : {summary['passed']}")
        print(f"Crashes          : {summary['crashes']}")
        print(f"Timeouts         : {summary['timeouts']}")
        print(f"Server errors    : {summary['server_errors']}")
        print(f"Other errors     : {summary['other_errors']}")
        print(f"\n[+] JSON report: {report_path}")

    except (ValueError, FileNotFoundError, OSError) as exc:
        print(f"[!] Error: {exc}", file=sys.stderr)
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())