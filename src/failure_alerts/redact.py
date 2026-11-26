"""Masks secrets and personal data before any text leaves Airflow."""

from __future__ import annotations

import re

_RULES: list[tuple[re.Pattern[str], str]] = [
    # scheme://user:password@host -> scheme://***:***@host
    (re.compile(r"(\b[a-z][a-z0-9+.-]*://)[^/\s:@]+:[^/\s@]+@", re.I), r"\1***:***@"),
    (re.compile(r"\bbearer\s+[a-z0-9._~+/=-]+", re.I), "Bearer ***"),
    (re.compile(r"\bsk-[a-z0-9_-]{16,}", re.I), "sk-***"),
    # password=..., token: ..., api_key="..."
    (
        re.compile(
            r"\b(password|passwd|pwd|secret|token|api[_-]?key|access[_-]?key|authorization)"
            r"(\s*[:=]\s*)([\"']?)[^\s\"',;]+",
            re.I,
        ),
        r"\1\2\3***",
    ),
    (re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"), "<email>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}\b"), "<ip>"),
    # long opaque strings: keys, hashes, base64 blobs
    (re.compile(r"\b[A-Za-z0-9+/_-]{32,}={0,2}"), "<redacted>"),
]


def redact(text: str | None) -> str:
    """Return ``text`` with credentials, e-mails, IPs and long tokens masked."""
    if not text:
        return ""
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text
