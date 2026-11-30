# Open Developer Toolkit (`odtk`)

[![CI](https://github.com/Pankaj2848-Up/open-source-developer-toolkit/actions/workflows/ci.yml/badge.svg)](https://github.com/Pankaj2848-Up/open-source-developer-toolkit/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

A lightweight collection of practical, privacy-conscious developer utilities for
everyday CSV, JSON, `.env` and Markdown checks.

`odtk` is a single command-line tool with four independent modules:

| Command | What it does |
|---|---|
| `odtk csv check` / `odtk csv clean` | Find ragged rows, bad headers, blank and duplicate rows, stray whitespace; write a cleaned copy |
| `odtk json check` / `odtk json format` | Pinpoint syntax errors with line, column, a context snippet and a plain-English hint; flag duplicate keys; pretty-print or minify |
| `odtk env check` / `odtk env example` | Validate `.env` syntax, duplicates and missing keys against `.env.example` — **without ever printing a value** |
| `odtk md check` | Find broken local links and `#anchors` in Markdown docs, offline |

Design goals:

- **Zero dependencies.** Pure Python standard library, Python 3.9+.
- **Offline and private.** Nothing is sent anywhere. The `.env` checker reports
  key names and line numbers only, so its output is safe to paste into a CI log
  or an issue.
- **CI-friendly.** Stable exit codes, machine-readable `--format json`, and
  stable issue codes (for example `CSV021`, `ENV020`) you can grep for.
- **Non-destructive.** Cleaning and formatting write new files and refuse to
  overwrite existing ones unless you pass `--force` (or `--in-place` for JSON).

## Installation

Requires Python 3.9 or newer.

```bash
# Straight from GitHub
pip install "git+https://github.com/Pankaj2848-Up/open-source-developer-toolkit.git"

# Or from a clone
git clone https://github.com/Pankaj2848-Up/open-source-developer-toolkit.git
cd open-source-developer-toolkit
pip install .
```

Check it worked:

```bash
odtk --version
```

You can also run it without installing, from a clone: `PYTHONPATH=src python -m odtk --help`.

## Usage

Every command accepts `--help`. The examples below use the sample files in
[`examples/`](examples/), so you can try them straight after cloning.

### CSV

```bash
odtk csv check examples/csv/customers.csv
```

```text
examples/csv/customers.csv:1:2: warning: header 'First Name' has surrounding whitespace [CSV012]
examples/csv/customers.csv:2:2: info: value has leading/trailing whitespace [CSV022]
examples/csv/customers.csv:2:3: info: value has leading/trailing whitespace [CSV022]
examples/csv/customers.csv:4: warning: blank row [CSV020]
examples/csv/customers.csv:5: error: row has 3 field(s), header has 4 [CSV021]
examples/csv/customers.csv:6: warning: duplicate of row 3 [CSV023]
...
1 error(s), 3 warning(s), 2 info
```

The delimiter (`,` `;` tab or `|`) is detected automatically; override it with `-d`.
Line numbers are real file lines, even when quoted fields span several lines.

Write a cleaned copy:

```bash
odtk csv clean examples/csv/customers.csv -o cleaned.csv --dedupe --normalize-headers
```

By default `clean` trims whitespace and drops blank rows. Opt-in flags:
`--dedupe`, `--normalize-headers` (to `lower_snake_case`), `--drop-malformed`,
`--output-delimiter`. Use `--no-trim` / `--keep-blank` to switch the defaults off.
See [`examples/csv/customers.cleaned.csv`](examples/csv/customers.cleaned.csv) for the output.

### JSON

```bash
odtk json check examples/json/broken.json
```

```text
examples/json/broken.json:3:34: error: Illegal trailing comma before end of array - hint: remove the trailing comma before the closing bracket [JSON002]
      "features": ["search", "export",],
                                     ^
```

Hints cover trailing commas, single quotes, comments, unquoted keys, missing
commas, Python literals (`True`, `None`) and trailing data. (The exact error
wording comes from your Python version.) Valid documents get a structure summary,
and duplicate keys — which most parsers silently overwrite — are flagged:

```bash
odtk json check examples/json/config.json
# examples/json/config.json: warning: duplicate key 'port' (2 occurrences); only the last value is kept by most parsers [JSON010]
```

Format:

```bash
odtk json format examples/json/config.json --sort-keys          # print to stdout
odtk json format data.json -o pretty.json --indent 4             # write a new file
odtk json format data.json --compact                             # minify
cat data.json | odtk json format -                               # stdin
odtk json format data.json --in-place                            # rewrite the file
```

### `.env` files

```bash
odtk env check examples/env/app.env
```

```text
examples/env/app.env: error: missing key 'SENTRY_DSN' (required by examples/env/app.env.example:5) [ENV020]
examples/env/app.env:4: warning: whitespace around '=' for key 'API_TOKEN' (many loaders do not accept this) [ENV002]
examples/env/app.env:5: warning: key 'DEBUG' has an empty value [ENV011]
examples/env/app.env:6: error: duplicate key 'APP_NAME' (first defined on line 2) [ENV010]
examples/env/app.env:7: error: invalid key name '2FA_SECRET' (use letters, digits and underscores; do not start with a digit) [ENV003]
examples/env/app.env:8: error: unterminated double-quoted value for key 'QUOTED' [ENV005]
examples/env/app.env:8: warning: key 'QUOTED' is not declared in examples/env/app.env.example [ENV021]
```

With no argument it checks `./.env`. It compares against `FILE.example` or a
`.env.example` in the same folder when one exists; choose another with
`--example`, or turn this off with `--no-example`. `--allow-empty` and
`--allow-extra` silence those warnings.

Generate a template with every value removed:

```bash
odtk env example .env -o .env.example
```

> Privacy: values are read only to decide whether they are empty or badly
> quoted. They are never printed, logged or included in JSON output. A test in
> the suite enforces this for every message type.

### Markdown links

```bash
odtk md check examples/markdown
```

```text
examples/markdown/README.md:4:30: error: broken link to 'faq.md' (file not found) [MD002]
examples/markdown/README.md:12:6: error: anchor '#configure-the-app' not found in 'guide.md' [MD003]
```

It checks inline links, images and reference definitions; validates `#anchors`
against headings using GitHub's slug rules (including `-1`, `-2` suffixes for
repeated headings and `<a name>` / `id` anchors); and ignores anything inside
code blocks or inline code. External URLs (`https://`, `mailto:` …) are
skipped, so the check is fast and needs no network. Use `--root` to resolve
`/absolute` links and `--exclude DIR` to skip folders (`.git`, `node_modules`
and virtualenvs are skipped automatically).

## Using it in CI

| Exit code | Meaning |
|---|---|
| `0` | No errors (warnings may be present) |
| `1` | Errors found — or any issue at all with `--strict` |
| `2` | Usage or file problem (missing file, would overwrite output, …) |

Example GitHub Actions step:

```yaml
- run: pip install "git+https://github.com/Pankaj2848-Up/open-source-developer-toolkit.git@v0.1.0"
- run: odtk md check docs README.md
- run: odtk json check config/*.json
- run: odtk env check .env.example --no-example --allow-empty
```

`--format json` prints `{"ok", "errors", "warnings", "issues": [...], "summary"}`
for scripts. The full list of issue codes is in [docs/issue-codes.md](docs/issue-codes.md).

## How it compares

There are excellent, more specialised tools: [csvkit](https://github.com/wireservice/csvkit)
for CSV, [jq](https://github.com/jqlang/jq) for querying JSON,
[dotenv-linter](https://github.com/dotenv-linter/dotenv-linter) for `.env`, and
[lychee](https://github.com/lycheeverse/lychee) or
[markdown-link-check](https://github.com/tcort/markdown-link-check) for links
(including external URLs). `odtk` does not try to replace them. It is for when
you want one small, dependency-free Python tool that covers the common checks
with consistent output and exit codes, works offline, and never echoes secrets.

## Development

```bash
git clone https://github.com/Pankaj2848-Up/open-source-developer-toolkit.git
cd open-source-developer-toolkit
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for the workflow and
[docs/good-first-issues.md](docs/good-first-issues.md) for starter tasks.

## Roadmap

Planned work is tracked in [ROADMAP.md](ROADMAP.md). Highlights: an HTTP
endpoint checker, a JSON Schema subset validator, CSV column-type inference,
and a pre-commit hook.

## Project files

- [CHANGELOG.md](CHANGELOG.md) — release history
- [CONTRIBUTING.md](CONTRIBUTING.md) — how to contribute
- [CODE_OF_CONDUCT.md](CODE_OF_CONDUCT.md) — community standards
- [SECURITY.md](SECURITY.md) — reporting vulnerabilities

## License

[MIT](LICENSE) © 2026 Pankaj Upreti
