"""Narrow structured-output LLM boundary; it exposes no executable tools."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Protocol


class LlmFailure(StrEnum):
    UNAVAILABLE = "unavailable"
    TIMEOUT = "timeout"
    RATE_LIMITED = "rate_limited"
    INVALID_RESPONSE = "invalid_response"


class LlmProviderError(Exception):
    def __init__(self, failure: LlmFailure) -> None:
        self.failure = failure
        super().__init__(failure.value)


@dataclass(frozen=True)
class LlmRequest:
    system_prompt: str
    user_prompt: str
    max_input_tokens: int
    max_output_tokens: int
    timeout_seconds: int
    tool_registry: tuple["ReadOnlyTool", ...]


@dataclass(frozen=True)
class LlmResponse:
    content: str
    input_tokens: int
    output_tokens: int
    estimated_cost_centimes: int
    model_version: str


@dataclass(frozen=True)
class ReadOnlyTool:
    name: str
    access: str = "read"

    def __post_init__(self) -> None:
        if not self.name or self.access != "read":
            raise ValueError("Only named read-only tools may be registered")


READ_ONLY_TOOL_REGISTRY = (ReadOnlyTool("authorized_campaign_context"),)


class StructuredLlmProvider(Protocol):
    async def generate(self, request: LlmRequest) -> LlmResponse: ...
