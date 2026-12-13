# Tabular Doctor

A lightweight Python command-line tool for checking data quality in CSV, Excel, and Parquet files.

[![Tests](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml/badge.svg)](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Features
- Detect empty and whitespace-only cells.
- Count duplicate data rows.
- Identify constant columns.
- Infer conservative column types (`integer`, `float`, `boolean`, `text`, or `empty`).
- Detect rows with the wrong number of fields in CSV input.
- Read CSV, Excel workbooks (`.xlsx`), and Parquet (`.parquet`).
- Select an Excel worksheet by name with `--sheet`; defaults to the active worksheet.
- Export a JSON report.
- Return a failing exit code when issues are found (useful in CI).
- Never modifies the source file.

## Install

CSV support has no runtime dependencies:

```bash
python -m pip install -e .
```

Install optional readers only for the formats you need:

```bash
python -m pip install -e ".[excel]"       # .xlsx
python -m pip install -e ".[parquet]"     # .parquet
python -m pip install -e ".[all-formats]" # both
```

Python 3.9+ is required. Excel support uses `openpyxl`; Parquet support uses `pyarrow`.

## Quick start

```bash
tabular-doctor profile examples/sample.csv
tabular-doctor profile customers.xlsx --sheet Customers
tabular-doctor profile events.parquet
```

Write a JSON report or fail a pipeline when issues are found:

```bash
tabular-doctor profile data.csv --json report.json
tabular-doctor profile data.parquet --fail-on-issues
```

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). Tabular Doctor performs transparent structural checks; it does not infer business rules or alter data.

## License

MIT. See [LICENSE](LICENSE).
