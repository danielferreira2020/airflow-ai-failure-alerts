# airflow-ai-failure-alerts

![tests](https://github.com/danielferreira2020/airflow-ai-failure-alerts/actions/workflows/tests.yml/badge.svg)
![python](https://img.shields.io/badge/python-3.10%2B-3776AB)
![airflow](https://img.shields.io/badge/Apache%20Airflow-2.x-017CEE)
![license](https://img.shields.io/badge/license-MIT-green)

Airflow callbacks that post a failure report to chat, with an LLM explaining **what happened, the probable cause and the next step**, behind guardrails that keep secrets out, resist prompt injection and never break the DAG.

> Generic, clean-room version of a pattern I run in production on a multi-tenant ETL. No company code or data.

## The message

```text
DAG failed: sales_load
Run: scheduled__2026-11-20T03:00:00+00:00
Duration: 4m12s · Tasks: 1 failed, 13 success
Failed task: load_sales
Error: OperationalError: connection timed out
Possible cause: TIMEOUT · The operation exceeded its time limit.

AI analysis (automatic suggestion)
What happened: The sales load hit a connection timeout against the source database.
Probable cause: The source database was probably slow or unavailable during the load window.
Next step: Check the source database health and rerun only load_sales.

Open the run in Airflow
```

## How it works

```mermaid
flowchart LR
    A[DAG fails] --> B[collector<br/>run metadata + log tail]
    B --> C[classify<br/>regex, cheap and deterministic]
    C --> D[redact<br/>secrets, e-mails, IPs]
    D --> E[Claude<br/>fixed JSON schema]
    E --> F[sanitize<br/>no links, no markup]
    F --> G[formatter]
    C --> G
    G --> H[Chat webhook]
```

1. **Collect.** Only real Airflow metadata: DagRun, task states and the last 2,000 characters of the failed task's log. Nothing is estimated.
2. **Classify first.** A regex classifier names the usual suspects (timeout, SQL, permission, rate limit...) or says *insufficient information*. It is cheap, works without the LLM and never claims certainty.
3. **Redact.** Passwords, tokens, URLs with credentials, e-mails, IPs and long opaque strings are masked before anything leaves Airflow. No table data is sent.
4. **Ask Claude, with a contract.** Structured outputs force a JSON object with `summary`, `cause` and `next_step`. The prompt allows "insufficient information" and forbids inventing facts.
5. **Treat the answer as untrusted.** Links and markup are stripped and each field is length-capped, because the log itself may carry text written to steer the model.
6. **Post.** One message to a Google Chat or Slack Incoming Webhook.

## Guardrails

| Risk | What the code does |
|---|---|
| The alert breaks the pipeline | The whole callback runs in one `try/except`. Webhook down, LLM down or unreadable log: one warning line, DAG state unchanged. |
| Slow or failing LLM | One attempt, 15 s timeout, no retries. Refusal, truncation, rate limit or bad JSON: the message goes out without the AI block. |
| Secrets in logs | `redact()` runs on everything sent to the model and on the error shown in chat. |
| Prompt injection from logs | Input fenced in `<input>`, the model told to ignore instructions inside it, the fence cannot be closed from the log, and the answer is sanitized. |
| Confident nonsense | Fixed schema, "insufficient information" is a valid answer, and the regex diagnosis stays in the message next to the AI suggestion. |

## Quick start

```bash
pip install git+https://github.com/danielferreira2020/airflow-ai-failure-alerts
```

```python
from failure_alerts import on_dag_failure, on_dag_success

with DAG(
    dag_id="sales_load",
    on_success_callback=on_dag_success,
    on_failure_callback=on_dag_failure,
    ...
) as dag:
    ...
```

A full example is in [`examples/example_dag.py`](examples/example_dag.py).

## Configuration

All environment variables are optional. Without `ALERTS_ENABLED=true` and a webhook, the callbacks do nothing.

| Variable | Default | What it does |
|---|---|---|
| `ALERTS_ENABLED` | `false` | Turns the alerts on |
| `ALERTS_WEBHOOK_URL` | | Google Chat or Slack Incoming Webhook (treat it as a secret) |
| `ALERTS_NOTIFY_SUCCESS` | `true` | Also post successful runs |
| `ALERTS_AI_ENABLED` | `false` | Adds the AI analysis to failures |
| `ANTHROPIC_API_KEY` | | Read by the Anthropic SDK |
| `ALERTS_ANTHROPIC_MODEL` | `claude-opus-5-5` | Model used for the analysis |
| `ALERTS_LANGUAGE` | `English` | Language of the AI analysis |
| `ALERTS_AI_TIMEOUT_SECONDS` | `15` | Hard limit for the LLM call |
| `ALERTS_MAX_MESSAGE_CHARS` | `4000` | Truncates long messages |
| `AIRFLOW_BASE_URL` | | Adds the "Open the run in Airflow" link |

## Tests

35 tests, no Airflow install and no API calls (test doubles for DagRun, TaskInstance and the Anthropic client).

```bash
pip install -e ".[dev]"
pytest
```

They cover: redaction of each secret type, every error category, refusal / truncation / bad JSON / API errors being dropped, the injected `</input>` staying fenced, links stripped from answers, webhook failures never raising, and "insufficient information" when there is no log.

## Design notes

- **Regex before the LLM.** Most failures repeat. The classifier gives a free first answer and a baseline to measure the LLM against.
- **Discard instead of repair.** An answer outside the schema is dropped, not "fixed". No suggestion is better than a broken one in the team's chat.
- **No new runtime pieces.** Plain HTTP to the webhook and the official SDK; the callback runs where Airflow already runs.

## Resumo em português

Callbacks do Airflow que mandam para o chat do time um relatório de falha da DAG, com uma análise por IA (o que houve, causa provável e próximo passo). Antes do LLM, um classificador por regex dá o primeiro diagnóstico, e os segredos são mascarados. A resposta precisa seguir um schema JSON fixo e é higienizada, porque o log é conteúdo não confiável. Nada disso pode derrubar a DAG: se a IA ou o webhook falharem, sai só uma linha de aviso no log.

## License

MIT
