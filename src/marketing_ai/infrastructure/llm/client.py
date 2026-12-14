"""Translate a provider transport into the safe structured LLM port."""

from __future__ import annotations

import asyncio
from time import perf_counter
from typing import Protocol

from marketing_ai.core.telemetry import traced
from marketing_ai.infrastructure.llm.metrics import REQUEST_DURATION, REQUESTS
from marketing_ai.infrastructure.llm.provider import (
    LlmFailure,
    LlmProviderError,
    LlmRequest,
    LlmResponse,
    StructuredLlmProvider,
)
from marketing_ai.observability.metrics import record_usage


class StructuredLlmTransport(Protocol):
    async def complete_json(
        self, *, system_prompt: str, user_prompt: str, max_output_tokens: int
    ) -> tuple[str, int, int, int, str]: ...


class LlmClient(StructuredLlmProvider):
    """Bound timeout/error translation; transports never receive tokens or tools."""

    def __init__(self, transport: StructuredLlmTransport) -> None:
        self._transport = transport

    @traced("llm.generate")
    async def generate(self, request: LlmRequest) -> LlmResponse:
        if any(tool.access != "read" for tool in request.tool_registry):
            raise ValueError("LLM tool registry must be read-only")
        started, outcome = perf_counter(), "unavailable"
        try:
            try:
                async with asyncio.timeout(request.timeout_seconds):
                    (
                        content,
                        input_tokens,
                        output_tokens,
                        cost,
                        model,
                    ) = await self._transport.complete_json(
                        system_prompt=request.system_prompt,
                        user_prompt=request.user_prompt,
                        max_output_tokens=request.max_output_tokens,
                    )
            except TimeoutError:
                outcome = "timeout"
                raise LlmProviderError(LlmFailure.TIMEOUT) from None
            except LlmProviderError as error:
                outcome = error.failure.value
                raise
            except Exception:
                raise LlmProviderError(LlmFailure.UNAVAILABLE) from None
            if (
                not isinstance(content, str)
                or any(
                    isinstance(value, bool) or not isinstance(value, int) or value < 0
                    for value in (input_tokens, output_tokens, cost)
                )
                or not isinstance(model, str)
                or not model
                or input_tokens > request.max_input_tokens
                or output_tokens > request.max_output_tokens
            ):
                outcome = "invalid_response"
                raise LlmProviderError(LlmFailure.INVALID_RESPONSE)
            outcome = "success"
            record_usage(input_tokens, output_tokens, cost)
            return LlmResponse(content, input_tokens, output_tokens, cost, model)
        except asyncio.CancelledError:
            outcome = "cancelled"
            raise
        finally:
            REQUESTS.labels(outcome).inc()
            REQUEST_DURATION.labels(outcome).observe(perf_counter() - started)
