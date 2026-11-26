"""Test doubles: no Airflow install and no real API calls are needed."""

from __future__ import annotations

import json
from datetime import datetime, timedelta
from types import SimpleNamespace

import pytest

from failure_alerts.config import Settings

START = datetime(2026, 11, 20, 3, 0, 0)


class FakeTaskInstance(SimpleNamespace):
    pass


class FakeDagRun:
    def __init__(self, task_instances, state="failed", dag_id="sales_load", run_id="scheduled__2026-11-20T03:00:00+00:00"):
        self.dag_id = dag_id
        self.run_id = run_id
        self.state = state
        self.start_date = START
        self.end_date = START + timedelta(minutes=4, seconds=12)
        self._task_instances = task_instances

    def get_task_instances(self):
        return self._task_instances


class FakeMessages:
    def __init__(self, response=None, error=None):
        self.response = response
        self.error = error
        self.calls = []

    def create(self, **kwargs):
        self.calls.append(kwargs)
        if self.error:
            raise self.error
        return self.response


class FakeClient:
    def __init__(self, response=None, error=None):
        self.beta = SimpleNamespace(messages=FakeMessages(response, error))

    @property
    def calls(self):
        return self.beta.messages.calls


def claude_response(payload, stop_reason="end_turn"):
    text = payload if isinstance(payload, str) else json.dumps(payload)
    return SimpleNamespace(stop_reason=stop_reason, content=[SimpleNamespace(type="text", text=text)])


GOOD_ANSWER = {
    "summary": "The sales load hit a connection timeout against the source database.",
    "cause": "The source database was probably slow or unavailable during the load window.",
    "next_step": "Check the source database health and rerun only load_sales.",
}


@pytest.fixture
def failed_context():
    tis = [
        FakeTaskInstance(task_id="extract_sales", state="success", try_number=1),
        FakeTaskInstance(task_id="load_sales", state="failed", try_number=2),
    ]
    return {"dag_run": FakeDagRun(tis), "exception": "OperationalError: connection timed out"}


@pytest.fixture
def log_reader():
    return lambda ti: "INFO starting load\nERROR psycopg2.OperationalError: connection timed out\n"


@pytest.fixture
def settings():
    return Settings(
        enabled=True,
        webhook_url="https://chat.example.com/webhook",
        ai_enabled=True,
        airflow_base_url="https://airflow.example.com",
    )
