"""OpenAI, Groq, Ollama, and generic OpenAI-compatible provider using httpx."""
from __future__ import annotations

import json
import logging
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.ai_providers.base import AIGenerationResult, BaseAIProvider
from app.security.redaction import redact_text

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

DEFAULT_ENDPOINTS = {
    "openai": "https://api.openai.com/v1",
    "groq": "https://api.groq.com/openai/v1",
    "ollama": "http://127.0.0.1:11434/v1",
    "openai_compatible": "http://127.0.0.1:8080/v1",
}


class OpenAICompatibleProvider(BaseAIProvider):
    def __init__(
        self,
        provider_name: str,
        model: str,
        api_key: str = "",
        base_url: str = "",
        temperature: float = 0.2,
        max_output_tokens: int = 4096,
    ) -> None:
        super().__init__(model, api_key, base_url, temperature, max_output_tokens)
        self.provider_name = provider_name
        ep = (base_url or DEFAULT_ENDPOINTS.get(provider_name, "")).rstrip("/")
        if provider_name == "ollama" and ep and not ep.endswith("/v1"):
            ep = f"{ep}/v1"
        self.endpoint = ep

    def _headers(self) -> dict[str, str]:
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[T],
        temperature: float | None = None,
    ) -> tuple[T, AIGenerationResult]:
        if self.provider_name in {"openai", "groq"} and not self.api_key:
            raise ValueError(f"{self.provider_name} API key is not configured.")

        schema_json = json.dumps(schema_model.model_json_schema())
        sys_with_schema = (
            f"{system_prompt}\n\nReturn ONLY a valid JSON object strictly matching this JSON Schema:\n{schema_json}"
        )
        payload = {
            "model": self.model,
            "temperature": self.temperature if temperature is None else temperature,
            "max_tokens": self.max_output_tokens,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": sys_with_schema},
                {"role": "user", "content": user_prompt},
            ],
        }
        url = f"{self.endpoint}/chat/completions"

        async with httpx.AsyncClient(timeout=90.0) as client:
            resp = await client.post(url, headers=self._headers(), json=payload)
            if resp.status_code >= 400:
                raise RuntimeError(f"{self.provider_name} HTTP {resp.status_code}: {redact_text(resp.text[:300])}")
            data = resp.json()
            content = data["choices"][0]["message"]["content"].strip()
            # Strip accidental markdown code fences
            if content.startswith("```"):
                content = content.strip("`").removeprefix("json").strip()
            parsed = json.loads(content)
            validated = schema_model.model_validate(parsed)
            usage = data.get("usage") or {}
            in_tok = usage.get("prompt_tokens") or self.estimate_tokens(sys_with_schema + user_prompt)
            out_tok = usage.get("completion_tokens") or self.estimate_tokens(content)
            return validated, AIGenerationResult(
                text=content,
                parsed_json=parsed,
                input_tokens_est=int(in_tok),
                output_tokens_est=int(out_tok),
                provider=self.provider_name,
                model=self.model,
            )

    async def test_connection(self) -> tuple[bool, str]:
        if self.provider_name in {"openai", "groq"} and not self.api_key:
            return False, f"No API key configured for {self.provider_name}."
        url = f"{self.endpoint}/models"
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code < 400:
                    return True, f"Connected to {self.provider_name} ({self.endpoint})."
                return False, f"{self.provider_name} returned HTTP {resp.status_code}."
        except Exception as exc:
            return False, f"{self.provider_name} connection error: {redact_text(str(exc))}"

    async def list_models(self) -> list[str]:
        url = f"{self.endpoint}/models"
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.get(url, headers=self._headers())
                if resp.status_code < 400:
                    items = resp.json().get("data") or []
                    return sorted({str(i.get("id")) for i in items if i.get("id")})
        except Exception:
            pass
        return []
