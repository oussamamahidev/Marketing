"""Concrete Responses HTTP connection; no tools, secret logging or write capability.

Existing graph/Pydantic validation remains authoritative. The configurable MAD
cost tariff estimates costs; no advertising FX or guessed exchange rate exists.
"""

import json
from pathlib import Path

import httpx2

from marketing_ai.ai.analysis_schemas import CampaignDiagnosis
from marketing_ai.ai.schemas import CampaignStrategy
from marketing_ai.core.config import Settings
from marketing_ai.infrastructure.llm.provider import LlmFailure, LlmProviderError


class OpenAiTransport:
    def __init__(self, settings: Settings, http: httpx2.AsyncClient) -> None:
        if (
            not settings.OPENAI_ENABLED
            or settings.OPENAI_API_KEY is None
            or settings.OPENAI_MODEL is None
            or settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS is None
            or settings.LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS is None
        ):
            raise ValueError("Complete explicit OpenAI configuration is required")
        self.settings, self.http = settings, http
        prompts = Path(__file__).parents[2] / "ai/prompts"
        self.schemas = {
            (prompts / "campaign_strategy.md").read_text(): CampaignStrategy.model_json_schema(),
            (prompts / "campaign_analysis.md").read_text(): CampaignDiagnosis.model_json_schema(),
        }

    async def complete_json(
        self, *, system_prompt: str, user_prompt: str, max_output_tokens: int
    ) -> tuple[str, int, int, int, str]:
        schema = self.schemas.get(system_prompt)
        if schema is None:
            raise LlmProviderError(LlmFailure.INVALID_RESPONSE)
        payload: dict[str, object] = {
            "model": self.settings.OPENAI_MODEL,
            "instructions": system_prompt + "\nRESPONSE_JSON_SCHEMA=" + json.dumps(schema),
            "input": [{"role": "user", "content": user_prompt}],
            "max_output_tokens": max_output_tokens,
            "store": False,
            "tools": [],
            "text": {"format": {"type": "json_object"}},
        }
        if self.settings.OPENAI_REASONING_EFFORT is not None:
            payload["reasoning"] = {"effort": self.settings.OPENAI_REASONING_EFFORT}
        assert self.settings.OPENAI_API_KEY is not None
        try:
            response = await self.http.post(
                "https://api.openai.com/v1/responses",
                headers={
                    "Authorization": "Bearer " + self.settings.OPENAI_API_KEY.get_secret_value()
                },
                json=payload,
                timeout=self.settings.LLM_REQUEST_TIMEOUT_SECONDS,
                follow_redirects=False,
            )
        except httpx2.TimeoutException:
            raise LlmProviderError(LlmFailure.TIMEOUT) from None
        except httpx2.RequestError:
            raise LlmProviderError(LlmFailure.UNAVAILABLE) from None
        if response.status_code == 429:
            raise LlmProviderError(LlmFailure.RATE_LIMITED)
        if response.status_code != 200:
            raise LlmProviderError(LlmFailure.UNAVAILABLE)
        try:
            body = response.json()
            usage = body["usage"]
            incoming, outgoing = usage["input_tokens"], usage["output_tokens"]
            model = body["model"]
            if (
                type(incoming) is not int
                or type(outgoing) is not int
                or incoming < 0
                or outgoing < 0
                or not isinstance(model, str)
                or not model
            ):
                raise ValueError
            chunks = [
                part["text"]
                for item in body["output"]
                if item.get("type") == "message"
                for part in item.get("content", [])
                if part.get("type") == "output_text"
            ]
            if any(not isinstance(chunk, str) for chunk in chunks):
                raise ValueError
            # Refusal/incomplete output is invalid graph input, never fabricated success.
            content = "".join(chunks) if body.get("status") == "completed" else ""
            assert self.settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS is not None
            assert self.settings.LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS is not None
            cost_numerator = (
                incoming * self.settings.LLM_INPUT_COST_CENTIMES_PER_MILLION_TOKENS
                + outgoing * self.settings.LLM_OUTPUT_COST_CENTIMES_PER_MILLION_TOKENS
            )
            # Tariff is centimes per million tokens: round the final sum up to a centime.
            cost = (cost_numerator + 1_000_000 - 1) // 1_000_000
            return content, incoming, outgoing, cost, model
        except ValueError, TypeError, KeyError, AttributeError:
            raise LlmProviderError(LlmFailure.INVALID_RESPONSE) from None
