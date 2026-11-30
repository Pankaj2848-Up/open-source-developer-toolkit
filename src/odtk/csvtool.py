"""CSV validation and cleaning.

``check_csv`` reports structural problems (ragged rows, bad headers,
whitespace, blank and duplicate rows). ``clean_csv`` applies safe,
opt-in fixes and writes a new file; it never edits the input in place.
"""

from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass
from typing import List, Optional, Tuple

from odtk.report import ERROR, INFO, WARNING, Report

_SNIFF_DELIMITERS = ",;\t|"


def _read_text(path: str, encoding: str) -> str:
    with open(path, "r", encoding=encoding, newline="") as fh:
        return fh.read()


def detect_delimiter(sample: str, default: str = ",") -> str:
    """Guess the delimiter from a text sample, falling back to ``default``."""
    try:
        return csv.Sniffer().sniff(sample[:8192], delimiters=_SNIFF_DELIMITERS).delimiter
    except csv.Error:
        return default


def parse_rows(text: str, delimiter: Optional[str] = None) -> Tuple[List[List[str]], str]:
    """Parse CSV text into rows. Returns ``(rows, delimiter_used)``."""
    rows, _, delim = parse_rows_with_lines(text, delimiter)
    return rows, delim


def parse_rows_with_lines(text: str, delimiter: Optional[str] = None):
    """Like :func:`parse_rows` but also returns the file line each record starts on."""
    delim = delimiter or detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delim, strict=True)
    rows, starts, prev = [], [], 0
    for row in reader:
        rows.append(row)
        starts.append(prev + 1)
        prev = reader.line_num
    return rows, starts, delim


def _is_blank(row: List[str]) -> bool:
    return all(cell.strip() == "" for cell in row)


def check_csv(path: str, delimiter: Optional[str] = None,
              encoding: str = "utf-8-sig") -> Report:
    report = Report()
    try:
        text = _read_text(path, encoding)
    except UnicodeDecodeError as exc:
        report.add(ERROR, "CSV001", f"file is not valid {encoding}: {exc.reason} "
                   f"at byte {exc.start}", file=path)
        return report

    if not text.strip():
        report.add(ERROR, "CSV002", "file is empty", file=path)
        return report

    try:
        rows, starts, delim = parse_rows_with_lines(text, delimiter)
    except csv.Error as exc:
        report.add(ERROR, "CSV003", f"could not parse CSV: {exc}", file=path)
        return report

    header = rows[0]
    width = len(header)
    seen_headers = {}
    for col, name in enumerate(header, start=1):
        stripped = name.strip()
        if stripped == "":
            report.add(ERROR, "CSV010", f"header in column {col} is empty",
                       file=path, line=1, column=col)
        elif stripped.lower() in seen_headers:
            report.add(ERROR, "CSV011",
                       f"duplicate header '{stripped}' (also column "
                       f"{seen_headers[stripped.lower()]})",
                       file=path, line=1, column=col)
        else:
            seen_headers[stripped.lower()] = col
        if name != stripped:
            report.add(WARNING, "CSV012", f"header '{stripped}' has surrounding whitespace",
                       file=path, line=1, column=col)

    seen_rows = {}
    blank = ragged = dup = ws = 0
    for row, idx in zip(rows[1:], starts[1:]):
        if _is_blank(row):
            blank += 1
            report.add(WARNING, "CSV020", "blank row", file=path, line=idx)
            continue
        if len(row) != width:
            ragged += 1
            report.add(ERROR, "CSV021",
                       f"row has {len(row)} field(s), header has {width}",
                       file=path, line=idx)
        for col, cell in enumerate(row, start=1):
            if cell != cell.strip():
                ws += 1
                report.add(INFO, "CSV022", "value has leading/trailing whitespace",
                           file=path, line=idx, column=col)
        key = tuple(c.strip() for c in row)
        if key in seen_rows:
            dup += 1
            report.add(WARNING, "CSV023", f"duplicate of row {seen_rows[key]}",
                       file=path, line=idx)
        else:
            seen_rows[key] = idx

    report.summary = {
        "delimiter": repr(delim),
        "columns": width,
        "data_rows": len(rows) - 1,
        "blank_rows": blank,
        "ragged_rows": ragged,
        "duplicate_rows": dup,
        "whitespace_cells": ws,
    }
    return report


_NON_WORD = re.compile(r"[^0-9a-zA-Z]+")


def normalize_header(name: str) -> str:
    """Turn a header into lower_snake_case, e.g. ``' First Name '`` -> ``first_name``."""
    return _NON_WORD.sub("_", name.strip()).strip("_").lower()


@dataclass
class CleanOptions:
    trim: bool = True
    drop_blank: bool = True
    dedupe: bool = False
    normalize_headers: bool = False
    drop_malformed: bool = False
    delimiter: Optional[str] = None
    output_delimiter: Optional[str] = None
    encoding: str = "utf-8-sig"


def clean_rows(rows: List[List[str]], opts: CleanOptions) -> Tuple[List[List[str]], dict]:
    """Apply cleaning to parsed rows. Returns ``(rows, stats)``."""
    stats = {"trimmed_cells": 0, "blank_rows_removed": 0,
             "duplicate_rows_removed": 0, "malformed_rows_removed": 0}
    if not rows:
        return rows, stats
    header = list(rows[0])
    if opts.trim:
        header = [h.strip() for h in header]
    if opts.normalize_headers:
        header = [normalize_header(h) for h in header]
    width = len(header)
    out = [header]
    seen = set()
    for row in rows[1:]:
        if opts.drop_blank and _is_blank(row):
            stats["blank_rows_removed"] += 1
            continue
        if opts.drop_malformed and len(row) != width:
            stats["malformed_rows_removed"] += 1
            continue
        if opts.trim:
            new = [c.strip() for c in row]
            stats["trimmed_cells"] += sum(1 for a, b in zip(row, new) if a != b)
            row = new
        if opts.dedupe:
            key = tuple(row)
            if key in seen:
                stats["duplicate_rows_removed"] += 1
                continue
            seen.add(key)
        out.append(row)
    stats["rows_written"] = len(out) - 1
    return out, stats


def clean_csv(src: str, dest: str, opts: CleanOptions) -> dict:
    text = _read_text(src, opts.encoding)
    rows, delim = parse_rows(text, opts.delimiter)
    cleaned, stats = clean_rows(rows, opts)
    with open(dest, "w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh, delimiter=opts.output_delimiter or delim,
                            lineterminator="\n")
        writer.writerows(cleaned)
    return stats
