"""Settings read from environment variables.

Nothing here is required for Airflow to start: without ALERTS_ENABLED=true and a
webhook URL, the callbacks simply do nothing.
"""

from __future__ import annotations

import os
from dataclasses import dataclass

DEFAULT_MODEL = "claude-opus-5-5"


def _flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    enabled: bool = False
    webhook_url: str | None = None
    notify_success: bool = True
    ai_enabled: bool = False
    anthropic_model: str = DEFAULT_MODEL
    language: str = "English"
    ai_timeout_seconds: float = 15.0
    webhook_timeout_seconds: float = 10.0
    max_message_chars: int = 4000
    airflow_base_url: str | None = None

    @property
    def can_notify(self) -> bool:
        return self.enabled and bool(self.webhook_url)

    @classmethod
    def from_env(cls) -> "Settings":
        base_url = (os.getenv("AIRFLOW_BASE_URL") or "").rstrip("/") or None
        return cls(
            enabled=_flag("ALERTS_ENABLED"),
            webhook_url=os.getenv("ALERTS_WEBHOOK_URL") or None,
            notify_success=_flag("ALERTS_NOTIFY_SUCCESS", default=True),
            ai_enabled=_flag("ALERTS_AI_ENABLED"),
            anthropic_model=os.getenv("ALERTS_ANTHROPIC_MODEL", DEFAULT_MODEL),
            language=os.getenv("ALERTS_LANGUAGE", "English"),
            ai_timeout_seconds=float(os.getenv("ALERTS_AI_TIMEOUT_SECONDS", "15")),
            webhook_timeout_seconds=float(os.getenv("ALERTS_WEBHOOK_TIMEOUT_SECONDS", "10")),
            max_message_chars=int(os.getenv("ALERTS_MAX_MESSAGE_CHARS", "4000")),
            airflow_base_url=base_url,
        )
