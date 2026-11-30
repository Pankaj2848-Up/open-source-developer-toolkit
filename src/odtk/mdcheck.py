"""Offline Markdown link checker.

Finds broken *local* links and anchors in Markdown files: links to files
that do not exist, ``#anchors`` that match no heading (using GitHub's
heading-slug rules), and empty link targets. External URLs are skipped
on purpose so the check is fast, deterministic and works offline.
"""

from __future__ import annotations

import os
import re
from typing import Dict, Iterable, List, Set, Tuple
from urllib.parse import unquote

from odtk.report import ERROR, WARNING, Report

_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")
_INLINE_CODE_RE = re.compile(r"(`+)(.+?)\1")
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*#*\s*$")
# [text](target "title") and ![alt](target)
_INLINE_LINK_RE = re.compile(r"(?P<bang>!?)\[(?P<text>[^\]]*)\]\(\s*(?P<target><[^>]*>|[^\s)]*)(?:\s+[\"'(][^)]*)?\s*\)")
_REF_DEF_RE = re.compile(r"^\s{0,3}\[(?P<label>[^\]]+)\]:\s*(?P<target><[^>]*>|\S+)")
_HTML_ANCHOR_RE = re.compile(r"<a\s+[^>]*(?:name|id)\s*=\s*[\"']([^\"']+)[\"']", re.I)
_SCHEME_RE = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*:")

MD_EXTENSIONS = (".md", ".markdown")


def github_slug(heading: str) -> str:
    """Approximate GitHub's heading anchor algorithm."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", heading)  # links -> text
    text = text.replace("`", "")
    text = re.sub(r"<[^>]+>", "", text)  # inline HTML
    text = text.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text, flags=re.UNICODE)
    return text.replace(" ", "-")


def _strip_code(lines: Iterable[str]) -> List[Tuple[int, str]]:
    """Yield (lineno, line) for lines outside fenced code, with inline code blanked."""
    out = []
    fence = None
    for lineno, line in enumerate(lines, start=1):
        m = _FENCE_RE.match(line)
        if m:
            marker = m.group(1)
            if fence is None:
                fence = marker[0] * len(marker)
                continue
            if marker[0] == fence[0] and len(marker) >= len(fence):
                fence = None
                continue
        if fence is not None:
            continue
        # Replace inline code with same-length filler so columns stay correct,
        # links inside code are not matched, and `code` link text is not "empty".
        out.append((lineno, _INLINE_CODE_RE.sub(lambda mm: "x" * len(mm.group(0)), line)))
    return out


def collect_anchors(text: str) -> Set[str]:
    anchors: Set[str] = set()
    counts: Dict[str, int] = {}
    for _, line in _strip_code(text.splitlines()):
        m = _HEADING_RE.match(line)
        if m:
            slug = github_slug(m.group(2))
            n = counts.get(slug, 0)
            anchors.add(slug if n == 0 else f"{slug}-{n}")
            counts[slug] = n + 1
        for name in _HTML_ANCHOR_RE.findall(line):
            anchors.add(name)
    return anchors


def extract_links(text: str) -> List[Tuple[int, int, str, bool, str]]:
    """Return (line, column, text, is_image, target) for each link in ``text``."""
    links = []
    for lineno, line in _strip_code(text.splitlines()):
        ref = _REF_DEF_RE.match(line)
        if ref:
            links.append((lineno, ref.start("target") + 1, ref.group("label"), False,
                          ref.group("target")))
            continue
        for m in _INLINE_LINK_RE.finditer(line):
            links.append((lineno, m.start() + 1, m.group("text"), bool(m.group("bang")),
                          m.group("target")))
    return links


class _AnchorCache:
    def __init__(self) -> None:
        self._cache: Dict[str, Set[str]] = {}

    def get(self, path: str) -> Set[str]:
        if path not in self._cache:
            with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
                self._cache[path] = collect_anchors(fh.read())
        return self._cache[path]


def check_file(path: str, report: Report, cache: _AnchorCache,
               root: str = None) -> int:
    with open(path, "r", encoding="utf-8-sig", errors="replace") as fh:
        text = fh.read()
    base = os.path.dirname(os.path.abspath(path))
    checked = 0
    for lineno, col, label, is_image, target in extract_links(text):
        target = target.strip()
        if target.startswith("<") and target.endswith(">"):
            target = target[1:-1]
        if target == "":
            report.add(ERROR, "MD001", f"link '{label}' has an empty target",
                       file=path, line=lineno, column=col)
            continue
        if _SCHEME_RE.match(target) or target.startswith("//"):
            continue  # external URL, mailto:, etc.
        checked += 1
        file_part, _, anchor = target.partition("#")
        file_part = unquote(file_part.split("?", 1)[0])
        if file_part == "":
            dest = os.path.abspath(path)
        elif file_part.startswith("/"):
            dest = os.path.normpath(os.path.join(root or base, file_part.lstrip("/")))
        else:
            dest = os.path.normpath(os.path.join(base, file_part))
        if not os.path.exists(dest):
            report.add(ERROR, "MD002", f"broken link to '{file_part}' (file not found)",
                       file=path, line=lineno, column=col)
            continue
        if anchor and dest.lower().endswith(MD_EXTENSIONS) and os.path.isfile(dest):
            anchor = unquote(anchor)
            if anchor not in cache.get(dest) and anchor.lower() not in cache.get(dest):
                where = "this file" if file_part == "" else f"'{file_part}'"
                report.add(ERROR, "MD003", f"anchor '#{anchor}' not found in {where}",
                           file=path, line=lineno, column=col)
        if label.strip() == "" and not is_image:
            report.add(WARNING, "MD004", "link has no visible text",
                       file=path, line=lineno, column=col)
    return checked


def iter_markdown(paths: Iterable[str], exclude: Iterable[str] = ()) -> List[str]:
    skip = {"node_modules", ".git", ".venv", "venv", "__pycache__", *exclude}
    found = []
    for p in paths:
        if os.path.isdir(p):
            for dirpath, dirnames, filenames in os.walk(p):
                dirnames[:] = sorted(d for d in dirnames if d not in skip)
                for f in sorted(filenames):
                    if f.lower().endswith(MD_EXTENSIONS):
                        found.append(os.path.join(dirpath, f))
        else:
            found.append(p)
    return found


def check_markdown(paths: Iterable[str], root: str = None,
                   exclude: Iterable[str] = ()) -> Report:
    report = Report()
    cache = _AnchorCache()
    files = iter_markdown(paths, exclude)
    links = 0
    for f in files:
        if not os.path.isfile(f):
            report.add(ERROR, "MD000", "path does not exist", file=f)
            continue
        links += check_file(f, report, cache, root)
    report.summary = {"files": len(files), "local_links_checked": links}
    return report
