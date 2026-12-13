"""Tabular profiling and data-quality checks."""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any, Iterable, Sequence


@dataclass(frozen=True)
class ColumnProfile:
    name: str
    missing: int
    unique: int
    constant: bool
    inferred_type: str


@dataclass(frozen=True)
class ProfileReport:
    file: str
    rows: int
    columns: int
    column_profiles: list[ColumnProfile]
    duplicate_rows: int
    malformed_rows: int
    malformed_row_numbers: list[int]

    @property
    def has_issues(self) -> bool:
        return bool(self.duplicate_rows or self.malformed_rows or
                    any(col.missing for col in self.column_profiles))

    def to_dict(self) -> dict[str, Any]:
        return {
            "file": self.file, "rows": self.rows, "columns": self.columns,
            "column_profiles": [asdict(col) for col in self.column_profiles],
            "duplicate_rows": self.duplicate_rows,
            "malformed_rows": self.malformed_rows,
            "malformed_row_numbers": self.malformed_row_numbers,
            "has_issues": self.has_issues,
        }


class CSVProfileError(ValueError):
    """Raised when an input file cannot be profiled."""


class OptionalDependencyError(CSVProfileError):
    """Raised when an optional file-format dependency is unavailable."""


def _infer_type(values: list[str]) -> str:
    """Infer a conservative, display-only type from non-empty values."""
    if not values:
        return "empty"
    lowered = {value.strip().lower() for value in values}
    if lowered <= {"true", "false", "yes", "no", "1", "0"} and (
        lowered & {"true", "false", "yes", "no"}
    ):
        return "boolean"
    try:
        for value in values:
            int(value.strip())
        return "integer"
    except ValueError:
        pass
    try:
        for value in values:
            float(value.strip())
        return "float"
    except ValueError:
        return "text"


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _profile_records(source: Path, header: Sequence[str],
                     records: Iterable[Sequence[Any]]) -> ProfileReport:
    if not header or any(not str(name).strip() for name in header):
        raise CSVProfileError("Header is empty or contains a blank column name.")
    names = [str(name) for name in header]
    columns: list[list[str]] = [[] for _ in names]
    seen: set[tuple[str, ...]] = set()
    duplicates, valid_rows = 0, 0
    malformed: list[int] = []
    for row_number, record in enumerate(records, start=2):
        row = [_stringify(value) for value in record]
        if len(row) != len(names):
            malformed.append(row_number)
            continue
        valid_rows += 1
        key = tuple(row)
        if key in seen:
            duplicates += 1
        else:
            seen.add(key)
        for index, value in enumerate(row):
            columns[index].append(value)

    profiles = []
    for name, values in zip(names, columns):
        present = [value for value in values if value.strip()]
        unique = len(set(present))
        profiles.append(ColumnProfile(name, len(values) - len(present),
                                      unique, bool(present) and unique == 1,
                                      _infer_type(present)))
    return ProfileReport(str(source), valid_rows, len(names), profiles,
                         duplicates, len(malformed), malformed)


def profile_csv(path: str | Path, *, encoding: str = "utf-8-sig") -> ProfileReport:
    """Profile a CSV without modifying it."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}")
    if not source.is_file():
        raise CSVProfileError(f"Expected a file, got: {source}")
    try:
        with source.open("r", encoding=encoding, newline="") as stream:
            reader = csv.reader(stream, strict=True)
            try:
                header = next(reader)
            except StopIteration as exc:
                raise CSVProfileError("CSV file is empty; a header row is required.") from exc
            report = _profile_records(source, header, reader)
    except UnicodeDecodeError as exc:
        raise CSVProfileError(f"Could not decode file using {encoding!r}.") from exc
    except csv.Error as exc:
        raise CSVProfileError(f"Invalid CSV data: {exc}") from exc
    return report


def profile_excel(path: str | Path, *, sheet: str | None = None) -> ProfileReport:
    """Profile the first worksheet, or a worksheet selected by name."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}")
    try:
        from openpyxl import load_workbook
    except ImportError as exc:
        raise OptionalDependencyError(
            "Excel support requires openpyxl. Install it with: "
            "python -m pip install 'tabular-doctor[excel]'"
        ) from exc
    try:
        workbook = load_workbook(source, read_only=True, data_only=True)
        if sheet is not None and sheet not in workbook.sheetnames:
            raise CSVProfileError(
                f"Worksheet {sheet!r} not found. Available sheets: {', '.join(workbook.sheetnames)}"
            )
        worksheet = workbook[sheet] if sheet else workbook.active
        rows = worksheet.iter_rows(values_only=True)
        try:
            header = next(rows)
        except StopIteration as exc:
            raise CSVProfileError("Excel worksheet is empty; a header row is required.") from exc
        return _profile_records(source, [_stringify(value) for value in header], rows)
    finally:
        if "workbook" in locals():
            workbook.close()


def profile_parquet(path: str | Path) -> ProfileReport:
    """Profile a Parquet file by iterating through Arrow record batches."""
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"Input file not found: {source}")
    try:
        import pyarrow.parquet as pq
    except ImportError as exc:
        raise OptionalDependencyError(
            "Parquet support requires pyarrow. Install it with: "
            "python -m pip install 'tabular-doctor[parquet]'"
        ) from exc
    parquet_file = pq.ParquetFile(source)
    header = parquet_file.schema_arrow.names

    def records():
        for batch in parquet_file.iter_batches():
            columns = [batch.column(index).to_pylist()
                       for index in range(batch.num_columns)]
            for row in zip(*columns):
                yield row

    return _profile_records(source, header, records())


def profile_file(path: str | Path, *, encoding: str = "utf-8-sig",
                 sheet: str | None = None) -> ProfileReport:
    """Profile CSV, XLSX, or Parquet files based on their extension."""
    suffix = Path(path).suffix.lower()
    if suffix == ".csv":
        if sheet is not None:
            raise CSVProfileError("--sheet can only be used with .xlsx files.")
        return profile_csv(path, encoding=encoding)
    if suffix == ".xlsx":
        return profile_excel(path, sheet=sheet)
    if suffix == ".parquet":
        if sheet is not None:
            raise CSVProfileError("--sheet can only be used with .xlsx files.")
        return profile_parquet(path)
    raise CSVProfileError(
        f"Unsupported file type {suffix or '(no extension)'!r}. "
        "Supported formats: .csv, .xlsx, .parquet."
    )
