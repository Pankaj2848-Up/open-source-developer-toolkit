import csv

from odtk import csvtool
from odtk.cli import main


def codes(report):
    return sorted(i.code for i in report.issues)


def write(tmp_path, name, text):
    p = tmp_path / name
    # Path.write_text(newline=...) needs Python 3.10+, so use open().
    with open(p, "w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    return str(p)


def test_clean_file_has_no_issues(tmp_path):
    f = write(tmp_path, "ok.csv", "id,name\n1,Asha\n2,Ravi\n")
    report = csvtool.check_csv(f)
    assert report.issues == []
    assert report.summary["data_rows"] == 2


def test_detects_ragged_blank_duplicate_and_whitespace(tmp_path):
    f = write(tmp_path, "bad.csv", "id,name\n1, Asha\n\n2\n1,Asha\n")
    report = csvtool.check_csv(f)
    assert codes(report) == ["CSV020", "CSV021", "CSV022", "CSV023"]
    assert report.has_errors


def test_header_problems(tmp_path):
    f = write(tmp_path, "h.csv", "id,,ID, name \n1,2,3,4\n")
    assert codes(csvtool.check_csv(f)) == ["CSV010", "CSV011", "CSV012"]


def test_line_numbers_account_for_multiline_fields(tmp_path):
    f = write(tmp_path, "m.csv", 'a,b\n1,"line one\nline two"\n3\n')
    ragged = [i for i in csvtool.check_csv(f).issues if i.code == "CSV021"]
    assert ragged[0].line == 4


def test_semicolon_delimiter_is_detected(tmp_path):
    f = write(tmp_path, "s.csv", "a;b;c\n1;2;3\n4;5;6\n")
    assert csvtool.check_csv(f).summary["delimiter"] == "';'"


def test_empty_and_undecodable_files(tmp_path):
    assert codes(csvtool.check_csv(write(tmp_path, "e.csv", ""))) == ["CSV002"]
    p = tmp_path / "latin.csv"
    p.write_bytes(b"name\ncaf\xe9\n")
    assert codes(csvtool.check_csv(str(p))) == ["CSV001"]


def test_normalize_header():
    assert csvtool.normalize_header(" First Name ") == "first_name"
    assert csvtool.normalize_header("E-mail (work)") == "e_mail_work"


def test_clean_csv(tmp_path):
    src = write(tmp_path, "in.csv", " First Name ,Age\n Asha ,30\n\nRavi,40\nRavi,40\nBad\n")
    out = str(tmp_path / "out.csv")
    stats = csvtool.clean_csv(src, out, csvtool.CleanOptions(
        dedupe=True, normalize_headers=True, drop_malformed=True))
    with open(out, newline="", encoding="utf-8") as fh:
        rows = list(csv.reader(fh))
    assert rows == [["first_name", "age"], ["Asha", "30"], ["Ravi", "40"]]
    assert stats["duplicate_rows_removed"] == 1
    assert stats["blank_rows_removed"] == 1
    assert stats["malformed_rows_removed"] == 1


def test_cli_clean_refuses_to_overwrite(tmp_path, capsys):
    src = write(tmp_path, "in.csv", "a\n1\n")
    out = write(tmp_path, "out.csv", "keep me")
    assert main(["csv", "clean", src, "-o", out]) == 2
    assert open(out).read() == "keep me"
    assert main(["csv", "clean", src, "-o", src, "--force"]) == 2


def test_cli_exit_codes(tmp_path, capsys):
    good = write(tmp_path, "g.csv", "a,b\n1,2\n")
    bad = write(tmp_path, "b.csv", "a,b\n1\n")
    assert main(["csv", "check", good]) == 0
    assert main(["csv", "check", bad]) == 1
    assert main(["csv", "check", str(tmp_path / "missing.csv")]) == 2
