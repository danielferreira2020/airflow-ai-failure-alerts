import pytest

from failure_alerts.classify import INSUFFICIENT, POSSIBLE, classify
from failure_alerts.redact import redact


@pytest.mark.parametrize(
    "raw, leaked",
    [
        ("password=hunter2 failed", "hunter2"),
        ("postgresql://etl:s3cret@db.internal:5432/sales", "s3cret"),
        ("Authorization: Bearer abc.def.ghi", "abc.def.ghi"),
        ("key sk-ant-api03-ABCDEFGHIJKLMNOPQRST", "ABCDEFGHIJKLMNOPQRST"),
        ("notify ana.silva@company.com", "ana.silva@company.com"),
        ("host 10.20.30.40 refused", "10.20.30.40"),
        ('api_key="0123456789abcdef"', "0123456789abcdef"),
    ],
)
def test_redact_masks_secrets_and_personal_data(raw, leaked):
    assert leaked not in redact(raw)


def test_redact_keeps_useful_text():
    assert redact("table sales has 0 rows") == "table sales has 0 rows"
    assert redact(None) == ""


@pytest.mark.parametrize(
    "text, category",
    [
        ("psycopg2.OperationalError: connection timed out", "TIMEOUT"),
        ("HTTP 429 Too Many Requests", "RATE_LIMIT"),
        ("Connection refused by host", "CONNECTION_ERROR"),
        ("403 Forbidden: missing bigquery.jobs.create", "PERMISSION_ERROR"),
        ("Unknown column 'amount' in 'field list'", "SQL_ERROR"),
        ("MemoryError while reading parquet", "RESOURCE_ERROR"),
        ("FileNotFoundError: /data/in.csv", "FILE_NOT_FOUND"),
        ("duplicate key value violates unique constraint", "DATA_VALIDATION"),
    ],
)
def test_classify_known_patterns_are_possible_causes(text, category):
    diagnosis = classify(text)
    assert diagnosis.category == category
    assert diagnosis.confidence == POSSIBLE


@pytest.mark.parametrize("text", [None, "", "   ", "something odd happened"])
def test_classify_never_guesses(text):
    assert classify(text).confidence == INSUFFICIENT
