# Tabular Doctor

[![Tests](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml/badge.svg)](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml)
[![PyPI](https://img.shields.io/pypi/v/tabular-doctor)](https://pypi.org/project/tabular-doctor/)
[![Python](https://img.shields.io/pypi/pyversions/tabular-doctor)](https://pypi.org/project/tabular-doctor/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

**A small, fast command-line data-quality checker for CSV files.** Find missing values, duplicate rows, constant columns, and malformed records before your data reaches an analysis or machine-learning pipeline.

## Features

- Counts missing values per column (empty cells and whitespace-only cells).
- Detects exact duplicate records.
- Identifies constant columns.
- Reports malformed rows with too many or too few fields.
- Exports a machine-readable JSON report.
- Optional non-zero exit status for CI pipelines.
- Read-only: the input CSV is never modified.

## Quick start

Requires Python 3.9 or newer.

```bash
python -m pip install -e .
tabular-doctor profile examples/sample.csv
```

Fail a pipeline when quality issues are found:

```bash
tabular-doctor profile data.csv --fail-on-issues
```

Write a JSON report:

```bash
tabular-doctor profile data.csv --json report.json
```

## Example output

```text
Tabular Doctor — data quality report
File: examples/sample.csv
Rows: 6 | Columns: 4

Column             Missing    Unique
customer_id              0         6
age                      1         5
city                     0         3
source                   0         1

Duplicate rows: 1
Constant columns: source
Malformed rows: 0
Issues found: yes
```

## Development

```bash
python -m pip install -e ".[dev]"
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for contribution guidelines and [CHANGELOG.md](CHANGELOG.md) for release notes.

## Scope and limitations

The first release focuses on CSV files and exact, transparent checks. It does not infer business rules, change values, or automatically delete records. Large files are currently loaded into memory; streaming support is planned.

## License

MIT. See [LICENSE](LICENSE).
