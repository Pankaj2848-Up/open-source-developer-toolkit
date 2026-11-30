"""JSON validation, error location and formatting.

Beyond ``json.loads`` this reports the exact line/column of syntax
errors with a context snippet and a plain-English hint, flags duplicate
object keys (which ``json`` silently overwrites) and summarises the
document's structure.
"""

from __future__ import annotations

import json
from typing import Any, List, Optional, Tuple

from odtk.report import ERROR, WARNING, Report


class _DuplicateTracker:
    def __init__(self) -> None:
        self.duplicates: List[str] = []

    def hook(self, pairs: List[Tuple[str, Any]]) -> dict:
        result: dict = {}
        for key, value in pairs:
            if key in result:
                self.duplicates.append(key)
            result[key] = value
        return result


def _hint(text: str, pos: int, msg: str) -> Optional[str]:
    before = text[:pos].rstrip()
    here = text[pos:pos + 2]
    if here.startswith("//") or here.startswith("/*"):
        return "JSON does not allow comments"
    if text[pos:pos + 1] == "'":
        return "JSON strings and keys must use double quotes, not single quotes"
    if "trailing comma" in msg.lower() or (before.endswith(",") and text[pos:pos + 1] in "]}"):
        return "remove the trailing comma before the closing bracket"
    if "Expecting property name" in msg and before.endswith(","):
        return "remove the trailing comma before the closing brace"
    if "Expecting property name" in msg:
        return "object keys must be double-quoted strings"
    if "Expecting ',' delimiter" in msg:
        return "a comma is probably missing between two values"
    if "Extra data" in msg:
        return "there is content after the end of the JSON value " \
               "(multiple documents? use JSON Lines instead)"
    word = text[pos:pos + 9]
    for bad, good in (("True", "true"), ("False", "false"), ("None", "null"),
                      ("NaN", "null"), ("undefined", "null")):
        if word.startswith(bad):
            return f"'{bad}' is not valid JSON; did you mean {good}?"
    return None


def _snippet(text: str, lineno: int, colno: int) -> str:
    lines = text.splitlines() or [""]
    line = lines[lineno - 1] if 0 < lineno <= len(lines) else ""
    # Keep long minified lines readable.
    start = max(0, colno - 40)
    shown = line[start:start + 80]
    caret = " " * (colno - 1 - start) + "^"
    return f"    {shown}\n    {caret}"


def _structure(value: Any, depth: int = 1, stats: Optional[dict] = None) -> dict:
    if stats is None:
        stats = {"max_depth": 0, "objects": 0, "arrays": 0, "strings": 0,
                 "numbers": 0, "booleans": 0, "nulls": 0}
    stats["max_depth"] = max(stats["max_depth"], depth)
    if isinstance(value, dict):
        stats["objects"] += 1
        for v in value.values():
            _structure(v, depth + 1, stats)
    elif isinstance(value, list):
        stats["arrays"] += 1
        for v in value:
            _structure(v, depth + 1, stats)
    elif isinstance(value, bool):
        stats["booleans"] += 1
    elif isinstance(value, (int, float)):
        stats["numbers"] += 1
    elif isinstance(value, str):
        stats["strings"] += 1
    else:
        stats["nulls"] += 1
    return stats


def parse_json(text: str) -> Tuple[Any, List[str]]:
    """Parse JSON, returning ``(value, duplicate_keys)``. Raises JSONDecodeError."""
    tracker = _DuplicateTracker()
    value = json.loads(text, object_pairs_hook=tracker.hook)
    return value, tracker.duplicates


def check_json_text(text: str, name: str = "<input>") -> Tuple[Report, Any]:
    report = Report()
    if not text.strip():
        report.add(ERROR, "JSON001", "input is empty", file=name)
        return report, None
    try:
        value, dups = parse_json(text)
    except json.JSONDecodeError as exc:
        hint = _hint(text, exc.pos, exc.msg)
        msg = exc.msg + (f" - hint: {hint}" if hint else "")
        msg += "\n" + _snippet(text, exc.lineno, exc.colno)
        report.add(ERROR, "JSON002", msg, file=name, line=exc.lineno, column=exc.colno)
        return report, None
    except RecursionError:
        report.add(ERROR, "JSON003", "document is nested too deeply to parse", file=name)
        return report, None
    for key in sorted(set(dups)):
        report.add(WARNING, "JSON010",
                   f"duplicate key '{key}' ({dups.count(key) + 1} occurrences); "
                   "only the last value is kept by most parsers", file=name)
    report.summary = {"top_level": type(value).__name__, **_structure(value)}
    return report, value


def read_text(path: str) -> str:
    with open(path, "r", encoding="utf-8-sig") as fh:
        return fh.read()


def check_json(path: str) -> Report:
    try:
        text = read_text(path)
    except UnicodeDecodeError as exc:
        report = Report()
        report.add(ERROR, "JSON000", f"file is not valid UTF-8 at byte {exc.start}", file=path)
        return report
    return check_json_text(text, path)[0]


def format_json(text: str, indent: Optional[int] = 2, sort_keys: bool = False,
                compact: bool = False) -> str:
    value, _ = parse_json(text)
    if compact:
        return json.dumps(value, separators=(",", ":"), sort_keys=sort_keys,
                          ensure_ascii=False)
    return json.dumps(value, indent=indent, sort_keys=sort_keys, ensure_ascii=False) + "\n"
