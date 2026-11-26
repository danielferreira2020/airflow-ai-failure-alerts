"""Posts a message to a chat Incoming Webhook (Google Chat or Slack). Never raises."""

from __future__ import annotations

import logging

import requests

from .config import Settings

logger = logging.getLogger(__name__)


def post(settings: Settings, text: str) -> bool:
    if not settings.webhook_url:
        return False
    try:
        response = requests.post(
            settings.webhook_url,
            json={"text": text},
            timeout=settings.webhook_timeout_seconds,
        )
        if response.ok:
            return True
        logger.warning("[ALERTS] webhook answered HTTP %s", response.status_code)
    except requests.RequestException as exc:
        logger.warning("[ALERTS] could not post the alert: %s", type(exc).__name__)
    return False
