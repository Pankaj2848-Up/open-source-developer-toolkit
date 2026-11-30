# Roadmap

This is a direction, not a promise. Ideas and pull requests are welcome — please
open an issue first for anything large so we can agree on the approach.

## 0.2 — quality of life

- `odtk csv check --schema columns.txt` to require specific columns
- CSV column-type inference (integer, decimal, date, email, empty) with a per-column report
- `odtk json check --jsonl` for JSON Lines files
- Colourised text output when writing to a terminal (respecting `NO_COLOR`)
- A [pre-commit](https://pre-commit.com) hook definition

## 0.3 — new modules

- `odtk http check URL` — a small endpoint checker (status, headers, timing,
  expected status/content-type assertions) using only the standard library
- A JSON Schema validator for a documented subset of the spec
- `odtk md check --external` as an opt-in, rate-limited external link check

## Later

- Configuration file (`[tool.odtk]` in `pyproject.toml`) for per-project defaults
- Publishing to PyPI
- Windows-specific test coverage in CI (already in the matrix; more edge cases wanted)
