import pytest
from tabular_doctor.profiler import CSVProfileError, profile_csv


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
        "count,price,active,label,blank\\n"
        "1,2.5,true,alpha,\\n"
        "2,3.0,false,beta,\\n",
        encoding="utf-8",
    )
    report = profile_csv(path)
    assert [col.inferred_type for col in report.column_profiles] == [
        "integer", "float", "boolean", "text", "empty"
    ]


def test_numeric_zero_and_one_are_not_inferred_as_boolean(tmp_path):
    path = tmp_path / "numeric.csv"
    path.write_text("flag\\n0\\n1\\n", encoding="utf-8")
    assert profile_csv(path).column_profiles[0].inferred_type == "integer"
