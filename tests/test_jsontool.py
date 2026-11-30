import json

import pytest

from odtk import jsontool
from odtk.cli import main


def check(text):
    return jsontool.check_json_text(text)[0]


def test_valid_json_summary():
    report = check('{"a": [1, "x", true, null, {"b": 2.5}]}')
    assert report.issues == []
    s = report.summary
    assert s["top_level"] == "dict"
    assert s["max_depth"] == 4
    assert (s["objects"], s["arrays"], s["numbers"], s["strings"],
            s["booleans"], s["nulls"]) == (2, 1, 2, 1, 1, 1)


def test_error_location_and_snippet():
    report = check('{\n  "a": 1,\n  "b" 2\n}')
    issue = report.issues[0]
    assert (issue.code, issue.line, issue.column) == ("JSON002", 3, 7)
    assert "^" in issue.message


@pytest.mark.parametrize("text, hint", [
    ('{"a": [1, 2,]}', "trailing comma"),
    ("{'a': 1}", "double quotes"),
    ('{"a": True}', "true"),
    ('{"a": 1} {"b": 2}', "after the end"),
    ('{"a": 1 // note\n}', "comments"),
    ('{"a": 1 "b": 2}', "comma is probably missing"),
])
def test_hints(text, hint):
    assert hint in check(text).issues[0].message


def test_duplicate_keys_warn():
    report = check('{"a": 1, "a": 2, "b": {"a": 3}}')
    assert [i.code for i in report.issues] == ["JSON010"]
    assert not report.has_errors


def test_empty_input():
    assert check("   ").issues[0].code == "JSON001"


def test_format_and_compact():
    assert jsontool.format_json('{"b":1,"a":[1,2]}', sort_keys=True) == \
        '{\n  "a": [\n    1,\n    2\n  ],\n  "b": 1\n}\n'
    assert jsontool.format_json('{ "a" : [ 1 , 2 ] }', compact=True) == '{"a":[1,2]}'


def test_unicode_is_preserved():
    assert "नमस्ते" in jsontool.format_json('{"greeting": "नमस्ते"}')


def test_cli_format_output_file(tmp_path, capsys):
    src = tmp_path / "in.json"
    src.write_text('{"z":1,"a":2}', encoding="utf-8")
    out = tmp_path / "out.json"
    assert main(["json", "format", str(src), "-o", str(out), "--sort-keys"]) == 0
    assert list(json.loads(out.read_text())) == ["a", "z"]
    # refuses to overwrite without --force
    assert main(["json", "format", str(src), "-o", str(out)]) == 2


def test_cli_format_invalid_input_fails(tmp_path, capsys):
    src = tmp_path / "bad.json"
    src.write_text("{", encoding="utf-8")
    assert main(["json", "format", str(src)]) == 1


def test_cli_check_json_output(tmp_path, capsys):
    src = tmp_path / "bad.json"
    src.write_text('[1,]', encoding="utf-8")
    assert main(["json", "check", str(src), "--format", "json"]) == 1
    data = json.loads(capsys.readouterr().out)
    assert data["ok"] is False and data["errors"] == 1
