import pytest

from odtk import mdcheck
from odtk.cli import main


@pytest.mark.parametrize("heading, slug", [
    ("Getting Started", "getting-started"),
    ("What's new in v2.0?", "whats-new-in-v20"),
    ("Use `odtk md` here", "use-odtk-md-here"),
    ("[Link](x.md) text", "link-text"),
    ("snake_case & more", "snake_case--more"),
])
def test_github_slug(heading, slug):
    assert mdcheck.github_slug(heading) == slug


def test_duplicate_headings_get_suffixes():
    anchors = mdcheck.collect_anchors("# Intro\n## Intro\n### Intro\n<a name=\"custom\"></a>\n")
    assert {"intro", "intro-1", "intro-2", "custom"} <= anchors


def test_links_in_code_are_ignored():
    text = "```\n[a](missing.md)\n```\nUse `[b](missing.md)` and [c](real.md)\n"
    assert [t for *_, t in mdcheck.extract_links(text)] == ["real.md"]


def test_code_formatted_link_text_is_not_empty(tmp_path):
    (tmp_path / "a.md").write_text("x", encoding="utf-8")
    (tmp_path / "b.md").write_text("[`a.md`](a.md) and [](a.md) and ![](a.md)\n", encoding="utf-8")
    report = mdcheck.check_markdown([str(tmp_path / "b.md")])
    assert [(i.code, i.column) for i in report.issues] == [("MD004", 20)]


def make_tree(tmp_path):
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "guide.md").write_text("# Guide\n## Install Steps\n", encoding="utf-8")
    (tmp_path / "image.png").write_bytes(b"")
    (tmp_path / "README.md").write_text("\n".join([
        "# Readme",
        "[ok](docs/guide.md#install-steps)",
        "[ok-self](#readme)",
        "![img](image.png)",
        "[web](https://example.com/missing)",
        "[mail](mailto:someone@example.com)",
        "[gone](docs/nope.md)",
        "[bad-anchor](docs/guide.md#nope)",
        "[bad-self](#nothing)",
        "[empty]()",
        "[ref]: docs/guide.md",
        "[abs](/docs/guide.md)",
        "[spaces](<docs/guide.md>)",
        "[encoded](docs/guide.md#Install-Steps)",
    ]), encoding="utf-8")
    return tmp_path


def test_check_markdown(tmp_path):
    root = make_tree(tmp_path)
    report = mdcheck.check_markdown([str(root)], root=str(root))
    found = sorted((i.code, i.line) for i in report.issues)
    assert found == [("MD001", 10), ("MD002", 7), ("MD003", 8), ("MD003", 9)]
    assert report.summary["files"] == 2


def test_cli_md_check(tmp_path, capsys):
    root = make_tree(tmp_path)
    assert main(["md", "check", str(root), "--root", str(root)]) == 1
    (root / "README.md").write_text("[ok](docs/guide.md)\n", encoding="utf-8")
    assert main(["md", "check", str(root)]) == 0


def test_missing_path_reported(tmp_path):
    report = mdcheck.check_markdown([str(tmp_path / "nope.md")])
    assert report.issues[0].code == "MD000"
