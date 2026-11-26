"""Minimal DAG wired to the alert callbacks. Two lines are all it takes."""

import pendulum
from airflow import DAG
from airflow.operators.bash import BashOperator

from failure_alerts import on_dag_failure, on_dag_success

with DAG(
    dag_id="example_sales_load",
    start_date=pendulum.datetime(2026, 1, 1, tz="UTC"),
    schedule="@daily",
    catchup=False,
    on_success_callback=on_dag_success,
    on_failure_callback=on_dag_failure,
) as dag:
    extract = BashOperator(task_id="extract_sales", bash_command="echo extracting")
    load = BashOperator(
        task_id="load_sales",
        # Simulates a timeout so you can see the alert end to end.
        bash_command="echo 'psycopg2.OperationalError: connection timed out' && exit 1",
    )
    extract >> load
