# Contributing

Thanks for your interest in improving `odtk`! Bug reports, documentation fixes,
tests and new checks are all welcome.

## Ground rules

- Be kind and constructive — see the [Code of Conduct](CODE_OF_CONDUCT.md).
- Keep the runtime **dependency-free** (standard library only). Test-only
  dependencies go in the `dev` extra.
- Keep it **offline and private by default**. Nothing may send data over the
  network unless the user explicitly asks for it, and the `.env` module must
  never output values.
- Don't change the meaning of an existing issue code; add a new one instead.

## Development setup

```bash
git clone https://github.com/<your-username>/open-source-developer-toolkit.git
cd open-source-developer-toolkit
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest
```

Try your change against the samples:

```bash
odtk csv check examples/csv/customers.csv
odtk md check .
```

## Making a change

1. Find or open an issue describing the problem. For larger changes, agree on
   the approach there first. [Good first issues](docs/good-first-issues.md) are
   a good place to start.
2. Create a branch: `git checkout -b fix/short-description`.
3. Write the code **and a test** that fails without your change.
4. Update `README.md`, `docs/issue-codes.md` and the `Unreleased` section of
   `CHANGELOG.md` if behaviour changes.
5. Run `pytest` and `odtk md check .` — both must pass.
6. Open a pull request using the template and link the issue.

## Code style

- Python 3.9+ compatible, type hints on public functions.
- Small functions, clear names, docstrings explaining *why* when it is not obvious.
- Error messages should say what is wrong and, where possible, how to fix it.

## Commit messages

Use the imperative mood and keep the first line under ~72 characters, for
example `Add --quiet flag to all check commands`.

## Reporting bugs and requesting features

Use the issue templates. For security problems, follow [SECURITY.md](SECURITY.md)
instead of opening a public issue.
