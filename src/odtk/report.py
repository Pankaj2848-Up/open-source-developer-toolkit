"""Shared issue model and output formatting for all odtk checkers."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Iterable, List, Optional

ERROR = "error"
WARNING = "warning"
INFO = "info"

_SEVERITY_ORDER = {ERROR: 0, WARNING: 1, INFO: 2}


@dataclass
class Issue:
    """A single finding produced by a checker."""

    severity: str
    code: str
    message: str
    file: Optional[str] = None
    line: Optional[int] = None
    column: Optional[int] = None

    def location(self) -> str:
        parts = [self.file or "<input>"]
        if self.line is not None:
            parts.append(str(self.line))
            if self.column is not None:
                parts.append(str(self.column))
        return ":".join(parts)


@dataclass
class Report:
    """A collection of issues plus optional summary data."""

    issues: List[Issue] = field(default_factory=list)
    summary: dict = field(default_factory=dict)

    def add(self, severity: str, code: str, message: str, **where) -> None:
        self.issues.append(Issue(severity, code, message, **where))

    def extend(self, issues: Iterable[Issue]) -> None:
        self.issues.extend(issues)

    @property
    def has_errors(self) -> bool:
        return any(i.severity == ERROR for i in self.issues)

    def count(self, severity: str) -> int:
        return sum(1 for i in self.issues if i.severity == severity)

    def sorted_issues(self) -> List[Issue]:
        return sorted(
            self.issues,
            key=lambda i: (i.file or "", i.line or 0, i.column or 0,
                           _SEVERITY_ORDER.get(i.severity, 9)),
        )

    def to_text(self) -> str:
        lines = []
        for i in self.sorted_issues():
            first, sep, rest = i.message.partition("\n")
            lines.append(f"{i.location()}: {i.severity}: {first} [{i.code}]{sep}{rest}")
        for key, value in self.summary.items():
            lines.append(f"{key}: {value}")
        lines.append(
            f"{self.count(ERROR)} error(s), {self.count(WARNING)} warning(s), "
            f"{self.count(INFO)} info"
        )
        return "\n".join(lines)

    def to_json(self) -> str:
        return json.dumps(
            {
                "ok": not self.has_errors,
                "errors": self.count(ERROR),
                "warnings": self.count(WARNING),
                "issues": [asdict(i) for i in self.sorted_issues()],
                "summary": self.summary,
            },
            indent=2,
        )

    def render(self, fmt: str = "text") -> str:
        return self.to_json() if fmt == "json" else self.to_text()
