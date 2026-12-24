"""PHI tripwire: fast pattern checks for direct identifiers.

This is a tripwire, not de-identification. It catches obvious identifiers (SSNs, phone
numbers, emails, MRNs, labeled dates of birth) before text leaves the process. Model-based
detection (e.g., Presidio) is layered on later.

We treat identifiers in synthetic data exactly as if they were real. That keeps the
pipeline production-shaped: the right fix is to stop identifiers reaching the model at
all (minimum necessary), not to whitelist fake ones.
"""

import re
from dataclasses import dataclass

_PATTERNS: dict[str, re.Pattern[str]] = {
    "SSN": re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
    "PHONE": re.compile(r"(?<!\d)(?:\+1[\s.-]?)?\(?\d{3}\)?[\s.-]\d{3}[\s.-]\d{4}(?!\d)"),
    "EMAIL": re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"),
    "MRN": re.compile(r"\bMRN\b[\s:#]*[A-Z0-9-]{4,}", re.IGNORECASE),
    "DOB": re.compile(
        r"\b(?:DOB|D\.O\.B\.|date of birth)\b[\s:]*\d{1,4}[/-]\d{1,2}[/-]\d{1,4}",
        re.IGNORECASE,
    ),
}


@dataclass(frozen=True)
class Finding:
    kind: str
    start: int
    end: int


def scan(text: str) -> list[Finding]:
    """Return identifier-like spans found in text. Never returns the matched values."""
    findings = [
        Finding(kind, m.start(), m.end())
        for kind, pattern in _PATTERNS.items()
        for m in pattern.finditer(text)
    ]
    return sorted(findings, key=lambda f: f.start)


def redact(text: str) -> str:
    """Replace identifier-like spans with [REDACTED:KIND] markers."""
    for kind, pattern in _PATTERNS.items():
        text = pattern.sub(f"[REDACTED:{kind}]", text)
    return text
