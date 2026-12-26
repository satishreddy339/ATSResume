"""Provider registry and secure runtime credential management."""
from __future__ import annotations

from typing import Any

from app.ai_providers.anthropic_provider import AnthropicProvider
from app.ai_providers.base import BaseAIProvider
from app.ai_providers.gemini_provider import RECOMMENDED_GEMINI_MODELS, GeminiProvider
from app.ai_providers.openai_compat_provider import DEFAULT_ENDPOINTS, OpenAICompatibleProvider
from app.config import get_settings
from app.db import get_db
from app.models.schemas import AIProviderConfigRequest, AIProviderStatus, AIProviderType
from app.security.redaction import mask_secret

PROVIDER_CATALOG: list[dict[str, Any]] = [
    {
        "id": AIProviderType.GEMINI.value,
        "name": "Google Gemini (Default)",
        "is_default": True,
        "is_local": False,
        "requires_key": True,
        "default_model": "gemini-3.8-flash",
        "models": RECOMMENDED_GEMINI_MODELS,
        "notes": "Uses official google-genai SDK with native structured JSON output.",
    },
    {
        "id": AIProviderType.OPENAI.value,
        "name": "OpenAI",
        "is_default": False,
        "is_local": False,
        "requires_key": True,
        "default_model": "gpt-4.1",
        "models": [{"id": "gpt-4.1", "label": "GPT-4.1"}, {"id": "gpt-4.1-mini", "label": "GPT-4.1 Mini"}],
        "base_url": DEFAULT_ENDPOINTS["openai"],
    },
    {
        "id": AIProviderType.ANTHROPIC.value,
        "name": "Anthropic Claude",
        "is_default": False,
        "is_local": False,
        "requires_key": True,
        "default_model": "claude-sonnet-4-5",
        "models": [{"id": "claude-sonnet-4-5", "label": "Claude Sonnet 4.5"}],
    },
    {
        "id": AIProviderType.GROQ.value,
        "name": "Groq",
        "is_default": False,
        "is_local": False,
        "requires_key": True,
        "default_model": "llama-3.3-70b-versatile",
        "models": [{"id": "llama-3.3-70b-versatile", "label": "Llama 3.3 70B Versatile"}],
        "base_url": DEFAULT_ENDPOINTS["groq"],
    },
    {
        "id": AIProviderType.OLLAMA.value,
        "name": "Ollama (Local Offline LLM)",
        "is_default": False,
        "is_local": True,
        "requires_key": False,
        "default_model": "llama3.1",
        "models": [{"id": "llama3.1", "label": "Llama 3.1 (Local)"}, {"id": "qwen2.5", "label": "Qwen 2.5 (Local)"}],
        "base_url": DEFAULT_ENDPOINTS["ollama"],
        "notes": "Runs 100% locally on your machine with zero external data transfer.",
    },
    {
        "id": AIProviderType.OPENAI_COMPATIBLE.value,
        "name": "Custom OpenAI-Compatible API",
        "is_default": False,
        "is_local": False,
        "requires_key": False,
        "default_model": "local-model",
        "models": [],
        "base_url": "",
    },
]

# Process-memory runtime API key override (never persisted in plaintext SQLite or exposed to frontend)
_RUNTIME_KEYS: dict[str, str] = {}


def _env_key_for_provider(provider: AIProviderType) -> str:
    s = get_settings()
    if provider == AIProviderType.GEMINI:
        return s.gemini_api_key
    if provider == AIProviderType.OPENAI:
        return s.openai_api_key
    if provider == AIProviderType.ANTHROPIC:
        return s.anthropic_api_key
    if provider == AIProviderType.GROQ:
        return s.groq_api_key
    if provider == AIProviderType.OPENAI_COMPATIBLE:
        return s.custom_openai_api_key
    return ""


def get_resolved_api_key(provider: AIProviderType) -> str:
    return _RUNTIME_KEYS.get(provider.value) or _env_key_for_provider(provider)


def get_active_config() -> dict[str, Any]:
    s = get_settings()
    saved = get_db().get_setting("ai_config", {}) or {}
    return {
        "provider": saved.get("provider", AIProviderType.GEMINI.value),
        "model": saved.get("model", s.gemini_default_model),
        "base_url": saved.get("base_url", ""),
        "temperature": float(saved.get("temperature", 0.2)),
        "max_output_tokens": int(saved.get("max_output_tokens", 4096)),
    }


def save_ai_config(req: AIProviderConfigRequest) -> AIProviderStatus:
    if req.clear_api_key:
        _RUNTIME_KEYS.pop(req.provider.value, None)
    elif req.api_key and req.api_key.strip():
        # Store ONLY in process memory — never persisted to SQLite or logged
        _RUNTIME_KEYS[req.provider.value] = req.api_key.strip()

    get_db().set_setting(
        "ai_config",
        {
            "provider": req.provider.value,
            "model": req.model,
            "base_url": (req.base_url or "").strip(),
            "temperature": req.temperature,
            "max_output_tokens": req.max_output_tokens,
        },
    )
    return get_ai_status()


def clear_all_runtime_keys() -> None:
    _RUNTIME_KEYS.clear()


def get_ai_status() -> AIProviderStatus:
    cfg = get_active_config()
    provider = AIProviderType(cfg["provider"])
    key = get_resolved_api_key(provider)
    consent = bool((get_db().get_setting("privacy_consent", {}) or {}).get("consent_granted", False))
    return AIProviderStatus(
        provider=provider,
        model=cfg["model"],
        has_api_key=bool(key),
        masked_key=mask_secret(key),
        base_url=cfg["base_url"] or DEFAULT_ENDPOINTS.get(provider.value, ""),
        temperature=cfg["temperature"],
        max_output_tokens=cfg["max_output_tokens"],
        available_providers=PROVIDER_CATALOG,
        consent_granted=consent,
        is_local_provider=(provider == AIProviderType.OLLAMA),
    )


def build_provider(override_provider: AIProviderType | None = None, override_model: str | None = None) -> BaseAIProvider:
    cfg = get_active_config()
    provider = override_provider or AIProviderType(cfg["provider"])
    model = override_model or cfg["model"]
    key = get_resolved_api_key(provider)
    base_url = cfg["base_url"] or (get_settings().ollama_base_url if provider == AIProviderType.OLLAMA else "")
    temp = cfg["temperature"]
    max_tok = cfg["max_output_tokens"]

    if provider == AIProviderType.GEMINI:
        return GeminiProvider(model=model, api_key=key, temperature=temp, max_output_tokens=max_tok)
    if provider == AIProviderType.ANTHROPIC:
        return AnthropicProvider(model=model, api_key=key, temperature=temp, max_output_tokens=max_tok)
    return OpenAICompatibleProvider(
        provider_name=provider.value,
        model=model,
        api_key=key,
        base_url=base_url,
        temperature=temp,
        max_output_tokens=max_tok,
    )
