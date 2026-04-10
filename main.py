#!/usr/bin/env python3
"""CLI entry point for the multi-agent bug analyzer.

Usage:
    python main.py --repo <path> --bug-report <file> --logs <file> [options]

All arguments fall back to .env values when not provided on the command line.
"""

import argparse
import json
import logging
import os
import sys

from dotenv import load_dotenv

# Load .env BEFORE anything else so defaults are available
load_dotenv()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Multi-agent bug analysis pipeline (Diagnosis → Reproduction → Fix Planner)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""\
examples:
  python main.py --repo ./myproject --bug-report bug.txt --logs app.log
  python main.py --repo ./myproject --bug-report bug.txt --logs app.log --execute-reproduction
  python main.py --repo ./myproject --bug-report bug.txt --logs app.log -o report.json
""",
    )

    parser.add_argument(
        "--repo",
        default=os.getenv("REPO_PATH", ""),
        help="Path to the repository to analyze (default: REPO_PATH from .env)",
    )
    parser.add_argument(
        "--bug-report",
        default=os.getenv("BUG_REPORT_PATH", ""),
        help="Path to the bug report text file (default: BUG_REPORT_PATH from .env)",
    )
    parser.add_argument(
        "--logs",
        default=os.getenv("LOGS_PATH", ""),
        help="Path to the log file (default: LOGS_PATH from .env)",
    )
    parser.add_argument(
        "--execute-reproduction",
        action="store_true",
        default=os.getenv("EXECUTE_REPRODUCTION", "false").lower() in ("1", "true", "yes"),
        help="Actually run the generated reproduction script (default: false)",
    )
    parser.add_argument(
        "-o", "--output",
        default=os.getenv("OUTPUT_PATH", ""),
        help="Path to write the JSON report (optional)",
    )

    return parser.parse_args()


def main() -> None:
    args = parse_args()

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)-8s [%(name)s] %(message)s",
    )

    # ── Validate required arguments ───────────────────────────────────
    missing = []
    if not args.repo:
        missing.append("--repo")
    if not args.bug_report:
        missing.append("--bug-report")
    if not args.logs:
        missing.append("--logs")
    if missing:
        print(
            f"Error: missing required arguments: {', '.join(missing)}\n"
            "Provide them on the command line or set corresponding variables in .env",
            file=sys.stderr,
        )
        sys.exit(1)

    if not os.path.isdir(args.repo):
        print(f"Error: --repo is not a directory: {args.repo}", file=sys.stderr)
        sys.exit(1)

    # ── Push CLI values into env so config.py & agents pick them up ───
    os.environ["REPO_PATH"] = args.repo
    os.environ["BUG_REPORT_PATH"] = args.bug_report
    os.environ["LOGS_PATH"] = args.logs
    os.environ["EXECUTE_REPRODUCTION"] = str(args.execute_reproduction).lower()
    if args.output:
        os.environ["OUTPUT_PATH"] = args.output

    # Deferred imports – config.py reads os.environ at import time
    from bug_analyzer.orchestrator import Orchestrator  # noqa: E402
    from bug_analyzer.utils import index_repository  # noqa: E402

    # ── Read input files ──────────────────────────────────────────────
    try:
        with open(args.bug_report, "r", encoding="utf-8") as f:
            bug_report_text = f.read()
    except FileNotFoundError:
        print(f"Error: bug report not found: {args.bug_report}", file=sys.stderr)
        sys.exit(1)

    try:
        with open(args.logs, "r", encoding="utf-8") as f:
            logs_text = f.read()
    except FileNotFoundError:
        print(f"Error: log file not found: {args.logs}", file=sys.stderr)
        sys.exit(1)

    # ── Index repository ──────────────────────────────────────────────
    print(f"\nIndexing repository: {args.repo} ...")
    count = index_repository(args.repo)
    print(f"Indexed {count} file(s).\n")

    if count == 0:
        print("Warning: no .py files found in the repository.", file=sys.stderr)

    # ── Run pipeline ──────────────────────────────────────────────────
    orchestrator = Orchestrator(execute_reproduction=args.execute_reproduction)
    report = orchestrator.run(bug_report_text, logs_text)

    # ── Output ────────────────────────────────────────────────────────
    orchestrator.print_report(report)

    if args.output:
        with open(args.output, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, default=str)
        print(f"\nFull report saved to: {args.output}")


if __name__ == "__main__":
    main()
