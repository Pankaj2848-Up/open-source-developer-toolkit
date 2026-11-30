from odtk import envtool
from odtk.cli import main

SECRET = "s3cr3t-VALUE-that-must-never-appear"


def write(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return str(p)


def codes(report):
    return sorted(i.code for i in report.issues)


def test_valid_file(tmp_path):
    f = write(tmp_path, ".env", "# comment\nA=1\nexport B='two words'\nC=\"x\\\"y\" # note\n")
    report = envtool.check_env(f)
    assert report.issues == []
    assert report.summary["keys"] == 3


def test_detects_common_problems(tmp_path):
    f = write(tmp_path, ".env", "\n".join([
        "A=1",
        "A=2",            # duplicate
        "B = 3",          # whitespace
        "1BAD=x",         # invalid key
        "no_equals",      # malformed
        "C=",             # empty
        'D="open',        # unterminated
        "lower=x",        # lower case key
        "E='a' trailing", # junk after quote
    ]))
    assert codes(envtool.check_env(f)) == [
        "ENV001", "ENV002", "ENV003", "ENV004", "ENV005", "ENV005", "ENV010", "ENV011"]


def test_compare_with_example(tmp_path):
    env = write(tmp_path, ".env", "A=1\nEXTRA=2\n")
    ex = write(tmp_path, ".env.example", "A=\nB=\n")
    report = envtool.check_env(env, ex)
    assert codes(report) == ["ENV020", "ENV021"]
    assert report.summary["missing_keys"] == 1
    assert codes(envtool.check_env(env, ex, allow_extra=True)) == ["ENV020"]


def test_values_are_never_printed(tmp_path, capsys):
    env = write(tmp_path, ".env", "\n".join([
        f"TOKEN={SECRET}",
        f"TOKEN={SECRET}",
        f"BAD KEY={SECRET}",
        f'Q="{SECRET}',
        f"SPACE = {SECRET}",
        f"lower={SECRET}",
    ]))
    for fmt in ("text", "json"):
        main(["env", "check", env, "--format", fmt])
        main(["env", "example", env])
        out = capsys.readouterr()
        assert SECRET not in out.out and SECRET not in out.err


def test_cli_auto_detects_example(tmp_path, capsys):
    env = write(tmp_path, ".env", "A=1\n")
    write(tmp_path, ".env.example", "A=\nB=\n")
    assert main(["env", "check", env]) == 1
    assert "missing key 'B'" in capsys.readouterr().out
    assert main(["env", "check", env, "--no-example"]) == 0


def test_generate_example(tmp_path):
    env = write(tmp_path, ".env", f"A={SECRET}\nexport B=2\nA=3\n")
    assert envtool.generate_example(env) == "A=\nB=\n"
