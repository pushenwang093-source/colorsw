from __future__ import annotations

import argparse
import sys

from . import export_result, inspect_fast, make_roi, run_fast, run_reference, self_test
from .version import __version__


COMMANDS = {
    "fast": ("Run the fast uniform-progress route.", run_fast.main),
    "reference": ("Run the general non-uniform reference/Viterbi route.", run_reference.main),
    "slow": ("Alias of reference.", run_reference.main),
    "roi": ("Create or standardize an ROI tif.", make_roi.main),
    "inspect": ("Export quick inspection PNGs and point curves.", inspect_fast.main),
    "export": ("Export route results with optional ROI.", export_result.main),
    "self-test": ("Run the minimal ColorSW self-test.", self_test.main),
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="colorsw",
        description="ColorSW command launcher.",
    )
    parser.add_argument(
        "command",
        nargs="?",
        choices=sorted(COMMANDS),
        help="Command to run.",
    )
    parser.add_argument(
        "--version",
        action="store_true",
        help="Show ColorSW version and exit.",
    )
    return parser


def print_command_summary() -> None:
    print("Commands:")
    for name in ("fast", "reference", "slow", "roi", "inspect", "export", "self-test"):
        description, _ = COMMANDS[name]
        print(f"  {name:<10} {description}")
    print("\nUse 'python colorsw.py COMMAND --help' for command-specific options.")


def main(argv: list[str] | None = None) -> int:
    if argv is None:
        argv = sys.argv[1:]
    if argv and argv[0] == "--version":
        print(f"ColorSW {__version__}")
        return 0
    if not argv or argv[0] in ("-h", "--help"):
        parser = build_parser()
        parser.print_help()
        print()
        print_command_summary()
        return 0

    command, remaining = argv[0], argv[1:]
    if command not in COMMANDS:
        parser = build_parser()
        parser.error(f"unknown command: {command}")

    _, handler = COMMANDS[command]
    return int(handler(remaining) or 0)


if __name__ == "__main__":
    raise SystemExit(main())
