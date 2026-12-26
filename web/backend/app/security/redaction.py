"""Logging filter and helpers to scrub secrets/API keys/tokens from logs and responses."""
from __future__ import annotations

import logging
import re
from typing import Any

# Patterns matching common API keys & auth headers
_SECRET_PATTERNS = [
    re.compile(r"AIza[0-9A-Za-z\-_]{20,}"),           # Google AI Studio / Gemini keys
    re.compile(r"sk-[A-Za-z0-9\-_]{16,}"),            # OpenAI / Anthropic / Groq-like keys
    re.compile(r"gsk_[A-Za-z0-9\-_]{16,}"),           # Groq keys
    re.compile(r"Bearer\s+[A-Za-z0-9\-_\.=]{10,}", re.IGNORECASE),
    re.compile(r"(api[_-]?key[\"']?\s*[:=]\s*[\"']?)([^\"'\s&]{6,})", re.IGNORECASE),
    re.compile(r"(authorization[\"']?\s*[:=]\s*[\"']?)([^\"'\s]{6,})", re.IGNORECASE),
]


def redact_text(value: str) -> str:
    """Replace sensitive tokens and API keys in a string with [REDACTED]."""
    if not value:
        return value
    result = value
    result = _SECRET_PATTERNS[0].sub("[REDACTED_GEMINI_KEY]", result)
    result = _SECRET_PATTERNS[1].sub("[REDACTED_API_KEY]", result)
    result = _SECRET_PATTERNS[2].sub("[REDACTED_GROQ_KEY]", result)
    result = _SECRET_PATTERNS[3].sub("Bearer [REDACTED_TOKEN]", result)
    result = _SECRET_PATTERNS[4].sub(r"\1[REDACTED]", result)
    result = _SECRET_PATTERNS[5].sub(r"\1[REDACTED]", result)
    return result


def mask_secret(secret: str | None) -> str:
    """Return a safe masked preview of a secret for UI display (never full key)."""
    if not secret:
        return ""
    s = secret.strip()
    if len(s) <= 8:
        return "****"
    return f"{s[:4]}...{s[-4:]}"


class SecretRedactionFilter(logging.Filter):
    """Logging filter that strips secrets from log records."""

    def filter(self, record: logging.LogRecord) -> bool:
        try:
            msg = record.getMessage()
            redacted = redact_text(msg)
            if redacted != msg:
                record.msg = redacted
                record.args = ()
        except Exception:
            pass
        return True


def install_redaction_filter() -> None:
    root = logging.getLogger()
    if not any(isinstance(f, SecretRedactionFilter) for f in root.filters):
        root.addFilter(SecretRedactionFilter())
    for handler in root.handlers:
        if not any(isinstance(f, SecretRedactionFilter) for f in handler.filters):
            handler.addFilter(SecretRedactionFilter())


def sanitize_dict(data: dict[str, Any]) -> dict[str, Any]:
    """Redact sensitive keys inside a dictionary before returning/logging."""
    sensitive = {"api_key", "key", "token", "secret", "password", "authorization"}
    out: dict[str, Any] = {}
    for k, v in data.items():
        if k.lower() in sensitive and isinstance(v, str):
            out[k] = mask_secret(v) if v else ""
        elif isinstance(v, dict):
            out[k] = sanitize_dict(v)
        elif isinstance(v, str):
            out[k] = redact_text(v)
        else:
            out[k] = v
    return out
