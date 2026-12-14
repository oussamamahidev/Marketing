"""Canary secrets, seller text and raw exceptions never enter formatted logs."""

import io
import logging

import pytest

from marketing_ai.core.logging import EVENTS, SafeFormatter


@pytest.mark.parametrize("json_output", [False, True])
def test_all_runtime_events_and_external_exceptions_drop_sensitive_fields(
    json_output: bool,
) -> None:
    canary = "authorization-oauth-vault-customer-prompt-canary"
    captured = io.StringIO()
    handler = logging.StreamHandler(captured)
    handler.setFormatter(SafeFormatter(json_output=json_output))
    logger = logging.Logger("p20-isolated")
    logger.addHandler(handler)
    for event in (*EVENTS, f"raw provider says {canary}"):
        try:
            raise RuntimeError(canary)
        except RuntimeError:
            logger.error(
                event,
                exc_info=True,
                extra={
                    "authorization": canary,
                    "cookie": canary,
                    "oauth_token": canary,
                    "encryption_key": canary,
                    "prompt": canary,
                    "customer_phone": canary,
                    "url": f"https://approved.test/?token={canary}",
                    "outcome": canary,
                    "seller_id": canary,
                },
            )
    logger.error("raw token %s", canary)
    output = captured.getvalue()
    assert canary not in output
    assert "http_admission_unavailable" in output
    assert "http_admission_limited" in output
    assert "external_log" in output


@pytest.mark.parametrize("json_output", [False, True])
@pytest.mark.parametrize(
    "event",
    [
        "assistant_run_finished",
        "performance_sync_complete",
        "commerce_sync_complete",
    ],
)
@pytest.mark.parametrize("shape", ["mapping", "sequence"])
def test_unexpected_outcome_types_cannot_trigger_logging_secret_fallback(
    monkeypatch: pytest.MonkeyPatch, json_output: bool, event: str, shape: str
) -> None:
    canary = "p20-sensitive-log-argument-canary"
    output, fallback = io.StringIO(), io.StringIO()
    monkeypatch.setattr("sys.stderr", fallback)
    monkeypatch.setattr(logging, "raiseExceptions", True)
    logger = logging.Logger("p20-malformed-extra")
    handler = logging.StreamHandler(output)
    handler.setFormatter(SafeFormatter(json_output=json_output))
    logger.addHandler(handler)
    outcome: object = {"token": canary} if shape == "mapping" else [canary]
    logger.error(event, canary, extra={"outcome": outcome, "authorization": canary})
    assert canary not in output.getvalue() + fallback.getvalue()
    assert not fallback.getvalue()
    assert event in output.getvalue()
