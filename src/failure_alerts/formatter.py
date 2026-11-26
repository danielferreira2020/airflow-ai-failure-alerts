"""Builds the chat message (Google Chat text syntax, readable in Slack too)."""

from __future__ import annotations

from .ai import AiExplanation
from .classify import POSSIBLE, Diagnosis
from .collector import RunReport
from .redact import redact

ERROR_SUMMARY_CHARS = 300


def _duration(seconds: float | None) -> str:
    if seconds is None:
        return "not available"
    minutes, secs = divmod(int(seconds), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h{minutes:02d}m{secs:02d}s" if hours else f"{minutes}m{secs:02d}s"


def _tasks(report: RunReport) -> str:
    if not report.task_states:
        return "not available"
    return ", ".join(f"{count} {state}" for state, count in sorted(report.task_states.items()))


def _truncate(text: str, limit: int) -> str:
    return text if len(text) <= limit else text[: limit - 1].rstrip() + "…"


def _header(report: RunReport, title: str) -> list[str]:
    return [
        f"*{title}:* `{report.dag_id}`",
        f"Run: `{report.run_id}`",
        f"Duration: {_duration(report.duration_seconds)} · Tasks: {_tasks(report)}",
    ]


def format_failure(
    report: RunReport,
    diagnosis: Diagnosis,
    ai: AiExplanation | None,
    max_chars: int = 4000,
) -> str:
    lines = _header(report, "DAG failed")
    if report.failed_task_id:
        lines.append(f"Failed task: `{report.failed_task_id}`")
    if report.error:
        lines.append(f"Error: {_truncate(redact(report.error), ERROR_SUMMARY_CHARS)}")
    if diagnosis.confidence == POSSIBLE:
        lines.append(f"*Possible cause:* {diagnosis.category} · {diagnosis.hint}")
    else:
        lines.append("*Cause:* insufficient information to determine it from the available log.")
    if ai is not None:
        lines += [
            "",
            "*AI analysis (automatic suggestion)*",
            f"*What happened:* {ai.summary}",
            f"*Probable cause:* {ai.cause}",
            f"*Next step:* {ai.next_step}",
        ]
    if report.run_url:
        lines += ["", f"<{report.run_url}|Open the run in Airflow>"]
    return _truncate("\n".join(lines), max_chars)


def format_success(report: RunReport, max_chars: int = 4000) -> str:
    lines = _header(report, "DAG succeeded")
    if report.run_url:
        lines += ["", f"<{report.run_url}|Open the run in Airflow>"]
    return _truncate("\n".join(lines), max_chars)
