"""Google Gemini provider using the official google-genai SDK (Dec 2026 verified models)."""
from __future__ import annotations

import asyncio
import json
import logging
from typing import TypeVar

from pydantic import BaseModel

from app.ai_providers.base import AIGenerationResult, BaseAIProvider
from app.security.redaction import redact_text

logger = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

# Verified current Gemini API model IDs (Dec 2026) from Google AI Studio docs.
# Avoid deprecated gemini-2.5-pro / gemini-2.5-flash / gemini-4-argon as defaults.
RECOMMENDED_GEMINI_MODELS = [
    {"id": "gemini-3.8-flash", "label": "Gemini 3.8 Flash (Default — fast & intelligent)"},
    {"id": "gemini-helium", "label": "Gemini Helium (High-volume efficiency & reasoning)"},
    {"id": "gemini-4-neon", "label": "Gemini 4 Neon (Frontier fast reasoning)"},
    {"id": "gemini-4-carbon", "label": "Gemini 4 Carbon (Deepest reasoning)"},
    {"id": "gemini-3.6-flash", "label": "Gemini 3.6 Flash"},
    {"id": "gemini-3.5-flash-lite", "label": "Gemini 3.5 Flash-Lite (Low cost / fast)"},
    {"id": "gemini-3.1-flash-lite", "label": "Gemini 3.1 Flash-Lite"},
]


class GeminiProvider(BaseAIProvider):
    provider_name = "gemini"

    def _build_client(self):
        from google import genai
        if not self.api_key:
            raise ValueError("Gemini API key is not configured.")
        return genai.Client(api_key=self.api_key)

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[T],
        temperature: float | None = None,
    ) -> tuple[T, AIGenerationResult]:
        from google.genai import types

        temp = self.temperature if temperature is None else temperature

        def _call():
            client = self._build_client()
            config = types.GenerateContentConfig(
                system_instruction=system_prompt,
                temperature=temp,
                max_output_tokens=self.max_output_tokens,
                response_mime_type="application/json",
                response_schema=schema_model,
            )
            return client.models.generate_content(
                model=self.model,
                contents=user_prompt,
                config=config,
            )

        last_err: Exception | None = None
        for attempt in range(3):
            try:
                resp = await asyncio.to_thread(_call)
                raw_text = (resp.text or "").strip()
                parsed_dict = json.loads(raw_text)
                validated = schema_model.model_validate(parsed_dict)
                usage = getattr(resp, "usage_metadata", None)
                in_tok = getattr(usage, "prompt_token_count", None) or self.estimate_tokens(system_prompt + user_prompt)
                out_tok = getattr(usage, "candidates_token_count", None) or self.estimate_tokens(raw_text)
                return validated, AIGenerationResult(
                    text=raw_text,
                    parsed_json=parsed_dict,
                    input_tokens_est=int(in_tok),
                    output_tokens_est=int(out_tok),
                    provider=self.provider_name,
                    model=self.model,
                )
            except Exception as exc:
                last_err = exc
                logger.warning("Gemini attempt %d failed: %s", attempt + 1, redact_text(str(exc)))
                if attempt < 2:
                    await asyncio.sleep(0.8 * (attempt + 1))

        raise RuntimeError(f"Gemini generation failed after retries: {redact_text(str(last_err))}")

    async def test_connection(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "No Gemini API key configured."

        def _ping():
            client = self._build_client()
            models = list(client.models.list())
            return len(models)

        try:
            count = await asyncio.to_thread(_ping)
            return True, f"Connected to Google Gemini API ({count} models accessible). Selected model: {self.model}"
        except Exception as exc:
            return False, f"Gemini connection error: {redact_text(str(exc))}"

    async def list_models(self) -> list[str]:
        if not self.api_key:
            return [m["id"] for m in RECOMMENDED_GEMINI_MODELS]

        def _list():
            client = self._build_client()
            names = []
            for m in client.models.list():
                name = getattr(m, "name", "") or ""
                if name.startswith("models/"):
                    name = name.split("/", 1)[1]
                if "gemini" in name.lower():
                    names.append(name)
            return sorted(set(names))

        try:
            found = await asyncio.to_thread(_list)
            return found or [m["id"] for m in RECOMMENDED_GEMINI_MODELS]
        except Exception:
            return [m["id"] for m in RECOMMENDED_GEMINI_MODELS]
