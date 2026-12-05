"""Command-line entry point for FUZR."""
import argparse
from pathlib import Path

from fuzr.core.runner import run_process_fuzzing, run_http_fuzzing


def build_parser():
    parser = argparse.ArgumentParser(prog="fuzr", description="FUZR educational fuzzing framework")
    sub = parser.add_subparsers(dest="mode", required=True)

    process = sub.add_parser("process", help="Fuzz a local executable through stdin")
    process.add_argument("--target", required=True, help="Path to target executable")
    process.add_argument("--iterations", type=int, default=100)
    process.add_argument("--timeout", type=float, default=2.0)

    http = sub.add_parser("http", help="Fuzz one authorized HTTP GET parameter")
    http.add_argument("--url", required=True)
    http.add_argument("--param", required=True)
    http.add_argument("--iterations", type=int, default=20)
    http.add_argument("--timeout", type=float, default=5.0)
    http.add_argument("--delay", type=float, default=0.5)

    return parser


def main():
    args = build_parser().parse_args()
    if args.iterations < 1:
        raise SystemExit("--iterations must be at least 1")

    if args.mode == "process":
        report = run_process_fuzzing(
            target=Path(args.target),
            iterations=args.iterations,
            timeout=args.timeout,
        )
    else:
        report = run_http_fuzzing(
            url=args.url,
            parameter=args.param,
            iterations=args.iterations,
            timeout=args.timeout,
            delay=args.delay,
        )

    print(f"Completed {report['summary']['total_tests']} tests.")
    print(f"Anomalies: {report['summary']['anomalies']}")
    print(f"Report: {report['report_path']}")


if __name__ == "__main__":
    main()
