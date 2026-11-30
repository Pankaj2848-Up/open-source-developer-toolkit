# Changelog

All notable changes to this project are documented here. The format is based on
[Keep a Changelog](https://keepachangelog.com/en/1.1.0/) and the project uses
[Semantic Versioning](https://semver.org/).

## [Unreleased]

## [0.1.1] - 2026-11-30

### Fixed

- `pytest` now works from a fresh clone without installing the package first.
- Test suite failed on Python 3.9 because a test helper used a 3.10-only API.
- CI: test Python 3.9 on macOS and Windows (Ubuntu runners no longer provide it),
  add Python 3.10 on Ubuntu, and update actions off deprecated Node 20.
- SECURITY.md: add a fallback way to request a private contact.

No changes to the `odtk` tool's behaviour.

## [0.1.0] - 2026-11-30

First public release.

### Added

- `odtk csv check` — ragged rows, empty/duplicate/whitespace headers, blank rows,
  duplicate rows and whitespace in values, with real file line numbers;
  automatic delimiter detection.
- `odtk csv clean` — writes a cleaned copy (trim, drop blank rows; optional
  dedupe, header normalisation, dropping malformed rows, delimiter conversion).
- `odtk json check` — syntax errors with line, column, snippet and hints;
  duplicate-key warnings; structure summary.
- `odtk json format` — pretty-print, sort keys, minify, stdin and in-place modes.
- `odtk env check` — syntax, key names, quoting, duplicates, empty values and
  comparison with `.env.example`, without printing values.
- `odtk env example` — generate a value-free `.env.example`.
- `odtk md check` — broken local links, missing files, GitHub-style anchor
  validation, empty links; ignores code blocks and external URLs.
- `--format json`, `--strict` and documented exit codes for CI use.
- Test suite, sample files, CI workflow and contributor documentation.

[Unreleased]: https://github.com/Pankaj2848-Up/open-source-developer-toolkit/compare/v0.1.1...HEAD
[0.1.1]: https://github.com/Pankaj2848-Up/open-source-developer-toolkit/compare/v0.1.0...v0.1.1
[0.1.0]: https://github.com/Pankaj2848-Up/open-source-developer-toolkit/releases/tag/v0.1.0
