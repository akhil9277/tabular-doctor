"""CSV profiling and data-quality checks."""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any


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
    """Raised when a CSV cannot be profiled."""



def _infer_type(values: list[str]) -> str:
    """Infer a conservative, display-only type from non-empty CSV values."""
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


def profile_csv(path: str | Path, *, encoding: str = "utf-8-sig") -> ProfileReport:
    """Profile a CSV without modifying it.

    Records with a field count different from the header are excluded from
    column statistics. Duplicate count counts repeats after the first record.
    """
    source = Path(path)
    if not source.exists():
        raise FileNotFoundError(f"CSV file not found: {source}")
    if not source.is_file():
        raise CSVProfileError(f"Expected a file, got: {source}")
    try:
        with source.open("r", encoding=encoding, newline="") as stream:
            reader = csv.reader(stream, strict=True)
            try:
                header = next(reader)
            except StopIteration as exc:
                raise CSVProfileError("CSV file is empty; a header row is required.") from exc
            if not header or any(not name.strip() for name in header):
                raise CSVProfileError("CSV header is empty or contains a blank column name.")
            columns = [[] for _ in header]
            seen: set[tuple[str, ...]] = set()
            duplicates, valid_rows = 0, 0
            malformed: list[int] = []
            for row in reader:
                if len(row) != len(header):
                    malformed.append(reader.line_num)
                    continue
                valid_rows += 1
                key = tuple(row)
                if key in seen:
                    duplicates += 1
                else:
                    seen.add(key)
                for i, value in enumerate(row):
                    columns[i].append(value)
    except UnicodeDecodeError as exc:
        raise CSVProfileError(f"Could not decode file using {encoding!r}.") from exc
    except csv.Error as exc:
        raise CSVProfileError(f"Invalid CSV data: {exc}") from exc

    profiles = []
    for name, values in zip(header, columns):
        present = [value for value in values if value.strip()]
        unique = len(set(present))
        profiles.append(ColumnProfile(name, len(values) - len(present),
                                      unique, bool(present) and unique == 1,
                                      _infer_type(present)))
    return ProfileReport(str(source), valid_rows, len(header), profiles,
                         duplicates, len(malformed), malformed)
