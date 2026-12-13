from tabular_doctor.cli import main


def test_json_output(tmp_path):
    source, output = tmp_path / "clean.csv", tmp_path / "report.json"
    source.write_text("id\n1\n2\n", encoding="utf-8")
    assert main(["profile", str(source), "--json", str(output)]) == 0
    assert '"rows": 2' in output.read_text(encoding="utf-8")


def test_fail_on_issues(tmp_path):
    source = tmp_path / "issues.csv"
    source.write_text("id\n1\n\n", encoding="utf-8")
    assert main(["profile", str(source), "--fail-on-issues"]) == 1


def test_missing_file_exit_code(tmp_path, capsys):
    assert main(["profile", str(tmp_path / "missing.csv")]) == 2
    assert "not found" in capsys.readouterr().err
