"""Low-cardinality metrics for bounded structured LLM requests."""

from prometheus_client import Counter, Histogram

REQUESTS = Counter(
    "marketing_ai_llm_requests_total", "Structured LLM request outcomes", ["outcome"]
)
REQUEST_DURATION = Histogram(
    "marketing_ai_llm_request_duration_seconds", "Structured LLM request latency", ["outcome"]
)
