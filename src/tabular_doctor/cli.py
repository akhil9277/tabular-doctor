"""Command-line interface."""
import argparse
import json
import sys
from pathlib import Path

from .profiler import CSVProfileError, profile_file


def _parser():
    parser = argparse.ArgumentParser(
        prog="tabular-doctor",
        description="Find data-quality issues in CSV, Excel, and Parquet files.",
    )
    commands = parser.add_subparsers(dest="command", required=True)
    profile = commands.add_parser("profile", help="Profile a tabular data file.")
    profile.add_argument("file")
    profile.add_argument("--json", dest="json_path", metavar="PATH")
    profile.add_argument("--fail-on-issues", action="store_true")
    profile.add_argument("--encoding", default="utf-8-sig",
                         help="Text encoding for CSV input (default: utf-8-sig).")
    profile.add_argument("--sheet", help="Worksheet name when profiling an .xlsx file.")
    return parser


def _render(report):
    lines = ["Tabular Doctor — data quality report",
             f"File: {report.file}",
             f"Rows: {report.rows} | Columns: {report.columns}", "",
             f"{'Column':<24} {'Type':<10} {'Missing':>8} {'Unique':>8} {'Constant':>10}",
             "-" * 66]
    for col in report.column_profiles:
        lines.append(
            f"{col.name[:24]:<24} {col.inferred_type:<10} {col.missing:>8} "
            f"{col.unique:>8} {str(col.constant):>10}"
        )
    lines += ["", f"Duplicate rows: {report.duplicate_rows}",
              f"Malformed rows: {report.malformed_rows}"]
    if report.malformed_row_numbers:
        lines.append("Malformed row numbers: " + ", ".join(map(str, report.malformed_row_numbers)))
    lines.append(f"Issues found: {'yes' if report.has_issues else 'no'}")
    return "\n".join(lines)


def main(argv=None):
    args = _parser().parse_args(argv)
    try:
        report = profile_file(args.file, encoding=args.encoding, sheet=args.sheet)
    except (FileNotFoundError, CSVProfileError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    print(_render(report))
    if args.json_path:
        try:
            Path(args.json_path).write_text(
                json.dumps(report.to_dict(), indent=2) + "\n", encoding="utf-8"
            )
        except OSError as exc:
            print(f"error: could not write JSON report: {exc}", file=sys.stderr)
            return 2
    return 1 if args.fail_on_issues and report.has_issues else 0
