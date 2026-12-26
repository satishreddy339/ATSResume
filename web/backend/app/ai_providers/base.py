"""Abstract base interface for AI providers."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TypeVar

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)


@dataclass
class AIGenerationResult:
    text: str
    parsed_json: dict | None = None
    input_tokens_est: int = 0
    output_tokens_est: int = 0
    provider: str = ""
    model: str = ""


class BaseAIProvider(ABC):
    provider_name: str = ""

    def __init__(
        self,
        model: str,
        api_key: str = "",
        base_url: str = "",
        temperature: float = 0.2,
        max_output_tokens: int = 4096,
    ) -> None:
        self.model = model
        self.api_key = api_key
        self.base_url = base_url
        self.temperature = temperature
        self.max_output_tokens = max_output_tokens

    @staticmethod
    def estimate_tokens(text: str) -> int:
        return max(1, len(text) // 4) if text else 0

    @abstractmethod
    async def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_model: type[T],
        temperature: float | None = None,
    ) -> tuple[T, AIGenerationResult]:
        """Generate structured JSON validated against schema_model."""

    @abstractmethod
    async def test_connection(self) -> tuple[bool, str]:
        """Quick connectivity check without transmitting user resume data."""

    async def list_models(self) -> list[str]:
        return []
