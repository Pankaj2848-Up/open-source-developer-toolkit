"""Validate ``.env`` files without ever revealing secret values.

Every message produced here refers to keys and line numbers only. The
parsed values are kept in memory just long enough to check whether they
are empty or have unbalanced quotes; they are never printed or returned.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, List, Optional

from odtk.report import ERROR, INFO, WARNING, Report

_KEY_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


@dataclass
class EnvEntry:
    key: str
    line: int
    empty: bool


def _value_problem(raw: str) -> Optional[str]:
    """Return a description of a quoting problem in ``raw``, or None."""
    value = raw.strip()
    if not value:
        return None
    q = value[0]
    if q in ("'", '"'):
        # Find the closing quote, honouring backslash escapes inside "...".
        i = 1
        while i < len(value):
            if q == '"' and value[i] == "\\":
                i += 2
                continue
            if value[i] == q:
                rest = value[i + 1:].strip()
                if rest and not rest.startswith("#"):
                    return "unexpected characters after closing quote"
                return None
            i += 1
        return f"unterminated {'double' if q == chr(34) else 'single'}-quoted value"
    if value.endswith(("'", '"')) and value[-1] not in value[:-1]:
        return "closing quote without an opening quote"
    return None


def _is_empty(raw: str) -> bool:
    value = raw.strip()
    if " #" in value and value[:1] not in ("'", '"'):
        value = value.split(" #", 1)[0].strip()
    return value in ("", '""', "''")


def parse_env(text: str, name: str, report: Report) -> List[EnvEntry]:
    entries: List[EnvEntry] = []
    for lineno, line in enumerate(text.splitlines(), start=1):
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        body = stripped
        if body.startswith("export "):
            body = body[len("export "):].lstrip()
        if "=" not in body:
            report.add(ERROR, "ENV001", "line is not in KEY=VALUE form",
                       file=name, line=lineno)
            continue
        key_part, raw_value = body.split("=", 1)
        key = key_part.strip()
        if key_part != key or raw_value[:1] in (" ", "\t"):
            report.add(WARNING, "ENV002",
                       f"whitespace around '=' for key '{key}' "
                       "(many loaders do not accept this)", file=name, line=lineno)
        if not _KEY_RE.match(key):
            report.add(ERROR, "ENV003", f"invalid key name '{key}' "
                       "(use letters, digits and underscores; do not start with a digit)",
                       file=name, line=lineno)
            continue
        if key != key.upper():
            report.add(INFO, "ENV004", f"key '{key}' is not UPPER_CASE",
                       file=name, line=lineno)
        problem = _value_problem(raw_value)
        if problem:
            report.add(ERROR, "ENV005", f"{problem} for key '{key}'",
                       file=name, line=lineno)
        entries.append(EnvEntry(key, lineno, _is_empty(raw_value)))
    return entries


def _read(path: str) -> str:
    with open(path, "r", encoding="utf-8-sig") as fh:
        return fh.read()


def check_env(path: str, example: Optional[str] = None,
              allow_empty: bool = False, allow_extra: bool = False) -> Report:
    report = Report()
    entries = parse_env(_read(path), path, report)

    first: Dict[str, int] = {}
    for e in entries:
        if e.key in first:
            report.add(ERROR, "ENV010",
                       f"duplicate key '{e.key}' (first defined on line {first[e.key]})",
                       file=path, line=e.line)
        else:
            first[e.key] = e.line
        if e.empty and not allow_empty:
            report.add(WARNING, "ENV011", f"key '{e.key}' has an empty value",
                       file=path, line=e.line)

    summary = {"keys": len(first)}
    if example:
        ex_report = Report()
        ex_entries = parse_env(_read(example), example, ex_report)
        # Problems in the template are worth knowing about too.
        report.extend(ex_report.issues)
        expected = {e.key: e.line for e in ex_entries}
        for key, line in expected.items():
            if key not in first:
                report.add(ERROR, "ENV020", f"missing key '{key}' "
                           f"(required by {example}:{line})", file=path)
        if not allow_extra:
            for key, line in first.items():
                if key not in expected:
                    report.add(WARNING, "ENV021",
                               f"key '{key}' is not declared in {example}",
                               file=path, line=line)
        summary["expected_keys"] = len(expected)
        summary["missing_keys"] = sum(1 for k in expected if k not in first)
    report.summary = summary
    return report


def generate_example(path: str) -> str:
    """Return a ``.env.example`` body listing the keys of ``path`` with values blanked."""
    report = Report()
    entries = parse_env(_read(path), path, report)
    seen = []
    for e in entries:
        if e.key not in seen:
            seen.append(e.key)
    return "".join(f"{k}=\n" for k in seen)
