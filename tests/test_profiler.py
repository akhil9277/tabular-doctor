import pytest

from tabular_doctor.profiler import (
    CSVProfileError,
    OptionalDependencyError,
    profile_csv,
    profile_excel,
    profile_file,
    profile_parquet,
)


def test_missing_duplicates_and_constant(tmp_path):
    path = tmp_path / "data.csv"
    path.write_text("id,city,source\n1,Paris,web\n2,,web\n2,,web\n", encoding="utf-8")
    report = profile_csv(path)
    assert report.rows == 3
    assert report.duplicate_rows == 1
    assert report.column_profiles[1].missing == 2
    assert report.column_profiles[2].constant


def test_malformed_rows(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("a,b\n1,2\n3\n4,5,6\n", encoding="utf-8")
    report = profile_csv(path)
    assert report.malformed_rows == 2
    assert report.malformed_row_numbers == [3, 4]
    assert report.rows == 1


def test_clean_file(tmp_path):
    path = tmp_path / "clean.csv"
    path.write_text("x,y\n1,a\n2,b\n", encoding="utf-8")
    assert not profile_csv(path).has_issues


def test_empty_file(tmp_path):
    path = tmp_path / "empty.csv"
    path.write_text("", encoding="utf-8")
    with pytest.raises(CSVProfileError, match="empty"):
        profile_csv(path)


def test_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        profile_csv(tmp_path / "missing.csv")


def test_infers_common_column_types(tmp_path):
    path = tmp_path / "types.csv"
    path.write_text(
        "count,price,active,label,blank\n"
        "1,2.5,true,alpha,\n"
        "2,3.0,false,beta,\n",
        encoding="utf-8",
    )
    report = profile_csv(path)
    assert [col.inferred_type for col in report.column_profiles] == [
        "integer", "float", "boolean", "text", "empty"
    ]


def test_numeric_zero_and_one_are_not_inferred_as_boolean(tmp_path):
    path = tmp_path / "numeric.csv"
    path.write_text("flag\n0\n1\n", encoding="utf-8")
    assert profile_csv(path).column_profiles[0].inferred_type == "integer"


def test_unsupported_extension(tmp_path):
    path = tmp_path / "data.txt"
    path.write_text("a\n1\n", encoding="utf-8")
    with pytest.raises(CSVProfileError, match="Supported formats"):
        profile_file(path)


def test_excel_profile_and_sheet_selection(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    path = tmp_path / "workbook.xlsx"
    workbook = openpyxl.Workbook()
    first = workbook.active
    first.title = "Customers"
    first.append(["id", "city"])
    first.append([1, "Kochi"])
    first.append([2, None])
    second = workbook.create_sheet("Orders")
    second.append(["order_id", "total"])
    second.append([10, 99.5])
    workbook.save(path)

    report = profile_excel(path, sheet="Customers")
    assert report.rows == 2
    assert report.columns == 2
    assert report.column_profiles[0].inferred_type == "integer"
    assert report.column_profiles[1].missing == 1
    assert profile_file(path, sheet="Orders").column_profiles[1].inferred_type == "float"


def test_parquet_profile(tmp_path):
    pa = pytest.importorskip("pyarrow")
    pq = pytest.importorskip("pyarrow.parquet")
    path = tmp_path / "data.parquet"
    table = pa.table({"id": [1, 2, 2], "name": ["A", None, "A"]})
    pq.write_table(table, path)

    report = profile_parquet(path)
    assert report.rows == 3
    assert report.duplicate_rows == 0
    assert report.column_profiles[0].inferred_type == "integer"
    assert report.column_profiles[1].missing == 1



def test_cli_json_report_and_fail_on_issues(tmp_path):
    import json

    from tabular_doctor.cli import main

    source = tmp_path / "issues.csv"
    output = tmp_path / "report.json"
    source.write_text("id,name\\n1,Alice\\n2,\\n", encoding="utf-8")

    exit_code = main([
        "profile", str(source), "--json", str(output), "--fail-on-issues"
    ])

    assert exit_code == 1
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["rows"] == 2
    assert report["column_profiles"][1]["missing"] == 1


def test_cli_returns_error_for_sheet_on_csv(tmp_path, capsys):
    from tabular_doctor.cli import main

    source = tmp_path / "data.csv"
    source.write_text("id\\n1\\n", encoding="utf-8")

    exit_code = main(["profile", str(source), "--sheet", "Sheet1"])

    captured = capsys.readouterr()
    assert exit_code == 2
    assert "--sheet can only be used with .xlsx" in captured.err
