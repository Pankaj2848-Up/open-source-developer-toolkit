# Good first issues

Small, well-scoped tasks for new contributors. Each one touches a single module
and needs a test. Comment on (or open) the matching GitHub issue before starting
so two people don't do the same work.

1. **`--quiet` flag** — print only the summary line, for noisy CI logs. (`cli.py`, `report.py`)
2. **`NO_COLOR`-aware colour output** — colour severities when stdout is a TTY. (`report.py`)
3. **CSV: warn on mixed line endings** — detect files that mix `\n` and `\r\n`. (`csvtool.py`)
4. **JSON: `--max-depth N`** — warn when nesting exceeds a limit. (`jsontool.py`)
5. **ENV: detect keys that differ only by case** — e.g. `API_KEY` and `api_key`. (`envtool.py`)
6. **Markdown: check links in HTML `<img src>` and `<a href>` tags.** (`mdcheck.py`)
7. **Markdown: warn on links to a directory that has no README.** (`mdcheck.py`)
8. **Docs: add a Windows PowerShell section to the README.**
9. **Tests: add a test for CSV files with a UTF-8 BOM and a semicolon delimiter together.**
10. **Pre-commit hook** — add `.pre-commit-hooks.yaml` exposing `odtk md check` and `odtk json check`.
