from dataclasses import replace

from conftest import GOOD_ANSWER, FakeClient, FakeDagRun, FakeTaskInstance, claude_response

from failure_alerts.callbacks import run


class Recorder:
    def __init__(self, error=None):
        self.messages = []
        self.error = error

    def __call__(self, settings, text):
        if self.error:
            raise self.error
        self.messages.append(text)
        return True


def test_failure_alert_with_ai_block(failed_context, log_reader, settings):
    poster = Recorder()
    client = FakeClient(claude_response(GOOD_ANSWER))

    run(failed_context, "failure", settings=settings, client=client, log_reader=log_reader, poster=poster)

    text = poster.messages[0]
    assert "*DAG failed:* `sales_load`" in text
    assert "Failed task: `load_sales`" in text
    assert "*Possible cause:* TIMEOUT" in text
    assert "*AI analysis (automatic suggestion)*" in text
    assert "Duration: 4m12s · Tasks: 1 failed, 1 success" in text
    assert "dag_run_id=scheduled__2026-11-20T03%3A00%3A00%2B00%3A00" in text


def test_ai_failure_still_sends_alert_without_ai_block(failed_context, log_reader, settings):
    poster = Recorder()

    run(failed_context, "failure", settings=settings, client=FakeClient(error=RuntimeError()),
        log_reader=log_reader, poster=poster)

    assert len(poster.messages) == 1
    assert "AI analysis" not in poster.messages[0]


def test_broken_webhook_never_raises(failed_context, log_reader, settings):
    run(failed_context, "failure", settings=settings, client=FakeClient(claude_response(GOOD_ANSWER)),
        log_reader=log_reader, poster=Recorder(error=ConnectionError("chat down")))


def test_unreadable_log_reports_insufficient_information(settings):
    tis = [FakeTaskInstance(task_id="load_sales", state="failed", try_number=1)]
    poster = Recorder()

    run({"dag_run": FakeDagRun(tis)}, "failure", settings=replace(settings, ai_enabled=False),
        log_reader=lambda ti: None, poster=poster)

    assert "insufficient information" in poster.messages[0]


def test_disabled_alerts_post_nothing(failed_context, log_reader, settings):
    poster = Recorder()

    run(failed_context, "failure", settings=replace(settings, enabled=False), log_reader=log_reader, poster=poster)
    run(failed_context, "failure", settings=replace(settings, webhook_url=None), log_reader=log_reader, poster=poster)

    assert poster.messages == []


def test_success_alert(settings):
    tis = [FakeTaskInstance(task_id="t1", state="success", try_number=1)]
    poster = Recorder()

    run({"dag_run": FakeDagRun(tis, state="success")}, "success", settings=settings, poster=poster)

    assert poster.messages[0].startswith("*DAG succeeded:* `sales_load`")


def test_long_messages_are_truncated(failed_context, settings):
    poster = Recorder()

    run(failed_context, "failure", settings=replace(settings, ai_enabled=False, max_message_chars=80),
        log_reader=lambda ti: "x", poster=poster)

    assert len(poster.messages[0]) <= 80
