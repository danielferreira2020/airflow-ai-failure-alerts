"""Cheap, deterministic error classification that runs before any LLM call.

A match is always reported as a *possible* cause: this is pattern matching over
log text, so it is probabilistic by design and never presented as certain.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

POSSIBLE = "possible"
INSUFFICIENT = "insufficient"


@dataclass(frozen=True)
class Diagnosis:
    category: str
    confidence: str
    hint: str


_RULES: list[tuple[str, re.Pattern[str], str]] = [
    (
        "TIMEOUT",
        re.compile(r"timed?[ _-]?out|timeout|deadline exceeded", re.I),
        "The operation exceeded its time limit.",
    ),
    (
        "RATE_LIMIT",
        re.compile(r"\b429\b|rate[ _-]?limit|too many requests|quota exceeded", re.I),
        "An API or service rejected the call for exceeding its limit.",
    ),
    (
        "CONNECTION_ERROR",
        re.compile(
            r"connection (refused|reset|aborted)|could not connect|can't connect|"
            r"name or service not known|temporary failure in name resolution",
            re.I,
        ),
        "The task could not reach a database, API or host.",
    ),
    (
        "PERMISSION_ERROR",
        re.compile(r"permission denied|access denied|forbidden|unauthori[sz]ed|\b40[13]\b", re.I),
        "Credentials are missing, expired or lack a required permission.",
    ),
    (
        "SQL_ERROR",
        re.compile(
            r"syntax error|unknown column|no such table|doesn't exist|does not exist|"
            r"invalid identifier|ambiguous column",
            re.I,
        ),
        "A query references something invalid or missing.",
    ),
    (
        "RESOURCE_ERROR",
        re.compile(r"memoryerror|out of memory|\boom\b|sigkill|no space left on device", re.I),
        "The worker ran out of memory or disk.",
    ),
    (
        "FILE_NOT_FOUND",
        re.compile(r"filenotfounderror|no such file or directory", re.I),
        "An expected file or path was not found.",
    ),
    (
        "DATA_VALIDATION",
        re.compile(r"validation failed|check failed|null value in column|duplicate key", re.I),
        "The data failed a validation or integrity check.",
    ),
]


def classify(text: str | None) -> Diagnosis:
    """Classify an error from the exception text and the end of the task log."""
    if not text or not text.strip():
        return Diagnosis("UNKNOWN", INSUFFICIENT, "No error text or log was available.")
    for category, pattern, hint in _RULES:
        if pattern.search(text):
            return Diagnosis(category, POSSIBLE, hint)
    return Diagnosis("UNKNOWN", INSUFFICIENT, "No known pattern matched. Check the full log.")
