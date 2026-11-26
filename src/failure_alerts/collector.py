"""Builds a run report from the Airflow callback context.

Only real Airflow metadata is used (DagRun, TaskInstances, the failed task's
log). Nothing is estimated: a value that is not available stays empty.
"""

from __future__ import annotations

import logging
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable
from urllib.parse import quote

logger = logging.getLogger(__name__)

LOG_TAIL_CHARS = 2000

LogReader = Callable[[Any], "str | None"]


def _state(value: Any) -> str:
    return str(getattr(value, "value", value) or "unknown").lower()


@dataclass
class RunReport:
    dag_id: str
    run_id: str
    state: str
    start: datetime | None = None
    end: datetime | None = None
    task_states: dict[str, int] = field(default_factory=dict)
    failed_task_id: str | None = None
    error: str | None = None
    log_tail: str | None = None
    run_url: str | None = None

    @property
    def duration_seconds(self) -> float | None:
        if self.start and self.end:
            return (self.end - self.start).total_seconds()
        return None


def read_airflow_log(task_instance: Any) -> str | None:
    """Best-effort read of a task log through Airflow's own log reader."""
    try:
        from airflow.utils.log.log_reader import TaskLogReader

        chunks, _ = TaskLogReader().read_log_chunks(
            task_instance, task_instance.try_number, metadata={}
        )
        parts = []
        for chunk in chunks:
            for item in chunk if isinstance(chunk, (list, tuple)) else [chunk]:
                parts.append(item[1] if isinstance(item, (list, tuple)) else str(item))
        return "\n".join(parts) or None
    except Exception as exc:  # the log backend varies a lot between deployments
        logger.warning("[ALERTS] could not read task log: %s", type(exc).__name__)
        return None


def collect(
    context: dict[str, Any],
    *,
    base_url: str | None = None,
    log_reader: LogReader | None = None,
) -> RunReport:
    dag_run = context.get("dag_run")
    dag_id = getattr(dag_run, "dag_id", None) or getattr(context.get("dag"), "dag_id", "unknown")
    run_id = getattr(dag_run, "run_id", None) or "unknown"

    task_instances = list(dag_run.get_task_instances()) if dag_run is not None else []
    task_states = dict(Counter(_state(ti.state) for ti in task_instances))
    failed = next((ti for ti in task_instances if _state(ti.state) == "failed"), None)

    error = context.get("exception") or context.get("reason")
    log_tail = None
    if failed is not None:
        log_tail = (log_reader or read_airflow_log)(failed)
        if log_tail:
            log_tail = log_tail[-LOG_TAIL_CHARS:]

    run_url = None
    if base_url:
        run_url = f"{base_url}/dags/{quote(dag_id)}/grid?dag_run_id={quote(run_id, safe='')}"

    return RunReport(
        dag_id=dag_id,
        run_id=run_id,
        state=_state(getattr(dag_run, "state", None)),
        start=getattr(dag_run, "start_date", None),
        end=getattr(dag_run, "end_date", None),
        task_states=task_states,
        failed_task_id=getattr(failed, "task_id", None),
        error=str(error) if error else None,
        log_tail=log_tail,
        run_url=run_url,
    )
