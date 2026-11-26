"""Airflow callbacks. The whole pipeline runs inside one try/except:
a broken webhook, a failing LLM or an unreadable log only produce a warning.
The DAG state never changes because of the alert.
"""

from __future__ import annotations

import logging
from typing import Any, Callable

from .ai import explain_failure
from .classify import classify
from .collector import LogReader, collect
from .config import Settings
from .formatter import format_failure, format_success
from .notifier import post

logger = logging.getLogger(__name__)

Poster = Callable[[Settings, str], bool]


def run(
    context: dict[str, Any],
    kind: str,
    *,
    settings: Settings | None = None,
    client: Any | None = None,
    log_reader: LogReader | None = None,
    poster: Poster | None = None,
) -> None:
    try:
        settings = settings or Settings.from_env()
        if not settings.can_notify:
            logger.info("[ALERTS] notification skipped: alerts disabled or no webhook")
            return
        if kind == "success" and not settings.notify_success:
            return

        report = collect(context, base_url=settings.airflow_base_url, log_reader=log_reader)
        if kind == "failure":
            diagnosis = classify("\n".join(filter(None, [report.error, report.log_tail])))
            ai = explain_failure(report, diagnosis, settings, client=client)
            text = format_failure(report, diagnosis, ai, settings.max_message_chars)
        else:
            text = format_success(report, settings.max_message_chars)

        (poster or post)(settings, text)
    except Exception as exc:
        logger.warning("[ALERTS] callback failed and was ignored: %s", type(exc).__name__)


def on_dag_failure(context: dict[str, Any]) -> None:
    run(context, "failure")


def on_dag_success(context: dict[str, Any]) -> None:
    run(context, "success")
