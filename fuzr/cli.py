
import argparse
import os
import sys

from fuzr import __version__
from fuzr.core.generators import generate_inputs
from fuzr.core.results import save_report
from fuzr.core.runner import run_http, run_process


# ---------------------------------------------------------------------------
# FUZR banner: neon cyan letters with neon red outlines.
# ---------------------------------------------------------------------------

BANNER_VERSION = __version__

_CYAN = "\033[38;5;51m"
_RED = "\033[38;5;196m"
_GREY = "\033[38;5;245m"
_BOLD = "\033[1m"
_RESET = "\033[0m"

_GLYPHS = {
    "F": [
        "#####",
        "#....",
        "####.",
        "#....",
        "#....",
        "#....",
    ],
    "U": [
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        "#...#",
        ".###.",
    ],
    "Z": [
        "#####",
        "...##",
        "..##.",
        ".##..",
        "##...",
        "#####",
    ],
    "R": [
        "####.",
        "#...#",
        "#...#",
        "####.",
        "#..#.",
        "#...#",
    ],
}


def _logo_grid(word="FUZR", gap=3, pad=1):
    """Generate the logo grid with fill and outline cells."""
    height = len(next(iter(_GLYPHS.values())))
    rows = ["" for _ in range(height)]

    for i, char in enumerate(word):
        for row in range(height):
            rows[row] += ("." * gap if i else "") + _GLYPHS[char][row]

    width = len(rows[0]) + 2 * pad

    rows = (
        ["." * width] * pad
        + ["." * pad + row + "." * pad for row in rows]
        + ["." * width] * pad
    )

    grid = []

    for y, row in enumerate(rows):
        output = []

        for x, char in enumerate(row):
            if char == "#":
                output.append("F")
                continue

            touching = any(
                0 <= y + dy < len(rows)
                and 0 <= x + dx < width
                and rows[y + dy][x + dx] == "#"
                for dy in (-1, 0, 1)
                for dx in (-1, 0, 1)
            )

            output.append("O" if touching else " ")

        grid.append(output)

    return grid


def _enable_windows_ansi():
    """Enable ANSI escape handling in Windows terminals."""
    if os.name != "nt":
        return True

    try:
        import ctypes
        from ctypes import wintypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)

        mode = wintypes.DWORD()

        if not kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            return False

        enable_virtual_terminal = 0x0004

        if mode.value & enable_virtual_terminal:
            return True

        return bool(
            kernel32.SetConsoleMode(
                handle,
                mode.value | enable_virtual_terminal,
            )
        )

    except Exception:
        return False


def _use_color(stream):
    """Detect ANSI color support and respect NO_COLOR."""
    if "NO_COLOR" in os.environ:
        return False

    if os.environ.get("FORCE_COLOR"):
        return _enable_windows_ansi()

    if not hasattr(stream, "isatty") or not stream.isatty():
        return False

    if os.environ.get("TERM") == "dumb":
        return False

    return _enable_windows_ansi()


def _can_encode(stream, text):
    """Check whether the terminal can display Unicode characters."""
    try:
        text.encode(getattr(stream, "encoding", None) or "ascii")
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def render_banner(stream=None, color=None):
    """Generate the complete FUZR banner."""
    stream = stream or sys.stdout

    if color is None:
        color = _use_color(stream)

    block = "\N{FULL BLOCK}"

    # Cyan solid fill and ASCII red outline.
    fill_char = block if _can_encode(stream, block) else "#"
    outline_char = "-"

    if color:
        cyan, red, grey, bold, reset = (
            _CYAN,
            _RED,
            _GREY,
            _BOLD,
            _RESET,
        )
    else:
        cyan, red, grey, bold, reset = ("",) * 5

    indent = "  "
    lines = []
    grid = _logo_grid()

    for row in grid:
        line = indent
        current_color = None

        for cell in row:
            if cell == "F":
                desired_color = cyan
                character = fill_char
            elif cell == "O":
                desired_color = red
                character = outline_char
            else:
                desired_color = None
                character = " "

            if color and desired_color != current_color:
                line += reset if current_color else ""

                if desired_color:
                    line += desired_color

                current_color = desired_color

            line += character * 2

        line += reset if current_color else ""
        lines.append(line.rstrip())

    logo_width = len(grid[0]) * 2

    def centre(text):
        return indent + " " * max(
            0,
            (logo_width - len(text)) // 2,
        )

    tagline = "[FIND. FUZZ. FIX.]"
    description = "AUTOMATED FUZZING & CRASH ANALYSIS FRAMEWORK"
    version = f"FUZR v{BANNER_VERSION}"

    lines.extend([
        "",
        centre(tagline) + bold + cyan + tagline + reset,
        centre(description) + grey + description + reset,
        centre(version) + grey + version + reset,
        "",
    ])

    return "\n".join(lines) + "\n"


def print_banner(stream=None):
    """Print the FUZR banner without interrupting execution."""
    stream = stream or sys.stdout

    try:
        stream.write(render_banner(stream))
        stream.flush()
    except Exception:
        pass


def colorize(text, color_code):
    """Apply ANSI color to terminal output."""
    if sys.stdout.isatty() and "NO_COLOR" not in os.environ:
        return f"\033[{color_code}m{text}\033[0m"

    return text


# ---------------------------------------------------------------------------
# HTTP fixed parameter handling
# ---------------------------------------------------------------------------

def parse_fixed_params(values):
    """Convert repeated KEY=VALUE arguments into a dictionary."""
    params = {}

    for value in values:
        if "=" not in value:
            raise ValueError(
                f"Invalid fixed parameter '{value}'. Use KEY=VALUE."
            )

        key, parameter_value = value.split("=", 1)

        if not key.strip():
            raise ValueError("Fixed parameter names cannot be empty.")

        if key in params:
            raise ValueError(f"Duplicate fixed parameter: {key}")

        params[key] = parameter_value

    return params


# ---------------------------------------------------------------------------
# Argument parser
# ---------------------------------------------------------------------------

def build_parser():
    parser = argparse.ArgumentParser(
        prog="fuzr",
        description="FUZR - Automated Fuzzing and Crash Analysis Framework",
        epilog=(
            "Use only against executables and web applications "
            "you own or are authorized to test."
        ),
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"%(prog)s {__version__}",
    )

    subparsers = parser.add_subparsers(
        dest="mode",
        required=True,
    )

    process_parser = subparsers.add_parser(
        "process",
        help="Fuzz a local executable.",
        description="Run generated test inputs against a local executable.",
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
        help="Fuzz one GET parameter on an authorized lab endpoint.",
        description=(
            "Send generated values to one GET query parameter. "
            "Use --fixed-param to preserve other required query parameters."
        ),
    )

    http_parser.add_argument(
        "--url",
        required=True,
        help="Full URL of the authorized lab endpoint.",
    )

    http_parser.add_argument(
        "--param",
        required=True,
        help="Query parameter to fuzz.",
    )

    http_parser.add_argument(
        "--fixed-param",
        action="append",
        default=[],
        metavar="KEY=VALUE",
        help="Additional fixed query parameter; may be repeated.",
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


# ---------------------------------------------------------------------------
# Results display
# ---------------------------------------------------------------------------

def print_summary(summary):
    print()

    print(colorize(
        "========== FUZR RESULTS ==========",
        "38;5;196",
    ))

    print(f"Total test cases : {summary['total']}")

    print(colorize(
        f"Passed           : {summary['passed']}",
        "32",
    ))

    print(colorize(
        f"Crashes          : {summary['crashes']}",
        "31" if summary["crashes"] else "37",
    ))

    print(f"Timeouts         : {summary['timeouts']}")
    print(f"Server errors    : {summary['server_errors']}")
    print(f"Other errors     : {summary['other_errors']}")


# ---------------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------------

def main():
    parser = build_parser()
    args = parser.parse_args()

    try:
        print_banner()

        inputs = generate_inputs(args.count, args.seed)

        if args.mode == "process":
            print(colorize(
                f"[*] Process mode: {args.target}",
                "38;5;51",
            ))

            results = run_process(
                args.target,
                inputs,
                args.timeout,
            )

            target = args.target

            metadata = {
                "input_count": args.count,
                "timeout_seconds": args.timeout,
                "random_seed": args.seed,
            }

        else:
            fixed_params = parse_fixed_params(args.fixed_param)

            if args.param in fixed_params:
                raise ValueError(
                    "The fuzzed parameter cannot also be a fixed parameter."
                )

            print(colorize(
                f"[*] HTTP mode: {args.url}",
                "38;5;51",
            ))

            print(f"[*] Fuzzing parameter: {args.param}")

            print(
                f"[*] Preserving parameters: "
                f"{', '.join(fixed_params.keys()) or 'None'}"
            )

            results = run_http(
                args.url,
                args.param,
                inputs,
                args.timeout,
                args.delay,
                fixed_params,
            )

            target = args.url

            metadata = {
                "parameter": args.param,
                "fixed_parameter_names": list(fixed_params.keys()),
                "input_count": args.count,
                "timeout_seconds": args.timeout,
                "request_delay_seconds": args.delay,
                "random_seed": args.seed,
            }

        json_path, summary = save_report(
            args.mode,
            target,
            results,
            metadata,
        )

        html_path = json_path.with_suffix(".html")

        print_summary(summary)

        print()

        print(colorize(
            f"[+] JSON report: {json_path}",
            "32",
        ))

        print(colorize(
            f"[+] HTML report: {html_path}",
            "32",
        ))

    except (ValueError, FileNotFoundError, OSError) as exc:
        print(colorize(
            f"[!] Error: {exc}",
            "31",
        ), file=sys.stderr)

        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
