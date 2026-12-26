"""Anthropic Claude provider using the official anthropic SDK."""
from __future__ import annotations

import asyncio
import json
from typing import TypeVar

from pydantic import BaseModel

from app.ai_providers.base import AIGenerationResult, BaseAIProvider
from app.security.redaction import redact_text

T = TypeVar("T", bound=BaseModel)


class AnthropicProvider(BaseAIProvider):
    provider_name = "anthropic"

    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[T],
        temperature: float | None = None,
    ) -> tuple[T, AIGenerationResult]:
        if not self.api_key:
            raise ValueError("Anthropic API key is not configured.")

        import anthropic

        schema_json = json.dumps(schema_model.model_json_schema())
        sys_prompt = f"{system_prompt}\n\nReturn ONLY a valid JSON object matching this JSON Schema:\n{schema_json}"
        temp = self.temperature if temperature is None else temperature

        def _call():
            client = anthropic.Anthropic(api_key=self.api_key)
            return client.messages.create(
                model=self.model,
                max_tokens=self.max_output_tokens,
                temperature=temp,
                system=sys_prompt,
                messages=[{"role": "user", "content": user_prompt}],
            )

        msg = await asyncio.to_thread(_call)
        content = "".join(block.text for block in msg.content if hasattr(block, "text")).strip()
        if content.startswith("```"):
            content = content.strip("`").removeprefix("json").strip()
        parsed = json.loads(content)
        validated = schema_model.model_validate(parsed)
        usage = getattr(msg, "usage", None)
        in_tok = getattr(usage, "input_tokens", None) or self.estimate_tokens(sys_prompt + user_prompt)
        out_tok = getattr(usage, "output_tokens", None) or self.estimate_tokens(content)
        return validated, AIGenerationResult(
            text=content,
            parsed_json=parsed,
            input_tokens_est=int(in_tok),
            output_tokens_est=int(out_tok),
            provider=self.provider_name,
            model=self.model,
        )

    async def test_connection(self) -> tuple[bool, str]:
        if not self.api_key:
            return False, "No Anthropic API key configured."
        try:
            import anthropic

            def _ping():
                client = anthropic.Anthropic(api_key=self.api_key)
                return list(client.models.list())

            models = await asyncio.to_thread(_ping)
            return True, f"Connected to Anthropic API ({len(models)} models)."
        except Exception as exc:
            return False, f"Anthropic connection error: {redact_text(str(exc))}"
