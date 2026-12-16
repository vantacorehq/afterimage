"""Command-line interface."""
from __future__ import annotations
import argparse
import json
import sys
from pathlib import Path
from . import __version__
from .engine import reconstruct
from .parsers import parse_files
from .report import render_html

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="afterimage", description="Reconstruct incidents from noisy logs.")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)
    analyze = sub.add_parser("analyze", help="Parse logs, correlate events, and detect anomalies.")
    analyze.add_argument("files", nargs="+", type=Path)
    analyze.add_argument("-o", "--output", type=Path, default=Path("afterimage-report.html"))
    analyze.add_argument("--strict", action="store_true")
    analyze.add_argument("--gap-threshold", type=float, default=30.0)
    analyze.add_argument("--burst-window", type=float, default=10.0)
    analyze.add_argument("--burst-min-errors", type=int, default=5)
    analyze.add_argument("--json-summary", action="store_true")
    return parser

def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    missing = [str(path) for path in args.files if not path.is_file()]
    if missing:
        print("Input file(s) not found: " + ", ".join(missing), file=sys.stderr)
        return 2
    try:
        events, errors = parse_files(args.files, strict=args.strict)
        incident = reconstruct(events, args.gap_threshold, args.burst_window, args.burst_min_errors)
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(render_html(incident), encoding="utf-8")
    except (OSError, ValueError) as exc:
        print(f"afterimage: {exc}", file=sys.stderr)
        return 2
    summary = {"events": len(events), "anomalies": len(incident.anomalies),
        "correlation_groups": len(incident.groups), "parse_errors": len(errors), "report": str(args.output)}
    if args.json_summary:
        print(json.dumps(summary, indent=2))
    else:
        print(f"Analyzed {len(events)} events from {len(args.files)} file(s).")
        print(f"Detected {len(incident.anomalies)} anomalies and {len(incident.groups)} correlation groups.")
        print(f"HTML report: {args.output.resolve()}")
        if errors:
            print(f"Skipped {len(errors)} malformed line(s); use --strict to fail instead.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
