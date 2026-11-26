"""Airflow callbacks that explain DAG failures in chat, with an LLM behind guardrails."""

from .callbacks import on_dag_failure, on_dag_success

__all__ = ["on_dag_failure", "on_dag_success"]
__version__ = "0.1.0"
