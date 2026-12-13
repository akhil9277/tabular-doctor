# Tabular Doctor

A lightweight Python command-line tool for checking CSV data quality.

[![Tests](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml/badge.svg)](https://github.com/akhil9277/tabular-doctor/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

## Features
- Detect empty and whitespace-only cells.
- Count duplicate data rows.
- Identify constant columns.
- Infer conservative column types (`integer`, `float`, `boolean`, `text`, or `empty`).
- Detect rows with the wrong number of fields.
- Export a JSON report.
- Return a failing exit code when issues are found (useful in CI).
- Never modifies the source CSV.

## Quick start
Python 3.9+ is required.

```bash
python -m pip install -e .
tabular-doctor profile examples/sample.csv
```

Write a JSON report or fail a pipeline when issues are found:

```bash
tabular-doctor profile data.csv --json report.json
tabular-doctor profile data.csv --fail-on-issues
```

## Development
```bash
python -m pip install -e ".[dev]"
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md). The first version focuses on transparent CSV checks; it does not infer business rules or alter data.

## License
MIT. See [LICENSE](LICENSE).
