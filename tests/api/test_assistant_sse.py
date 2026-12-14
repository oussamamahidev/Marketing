"""Real HTTP/SSE framing, authorization, safe errors and actual ASGI disconnect."""

import asyncio
import json
from typing import Any
from uuid import uuid4

import pytest
from fastapi import FastAPI
from httpx2 import AsyncClient
from starlette.types import Message, Scope

from marketing_ai.api.v1.assistant import assistant_limits, get_assistant_sender
from marketing_ai.application.assistant.router import AssistantIntentRouter
from marketing_ai.application.assistant.send_message import SendMessage
from marketing_ai.core.config import Settings
from marketing_ai.core.errors import ErrorCode
from tests.api.test_authentication import signed_identity
from tests.support.assistant import Actions, MemoryAssistant

pytestmark = pytest.mark.anyio


def setup(
    app: FastAPI, settings: Settings
) -> tuple[MemoryAssistant, Actions, SendMessage, dict[str, str]]:
    seller_id, campaign_id = uuid4(), uuid4()
    memory, actions = MemoryAssistant(), Actions(seller_id, campaign_id)
    sender = SendMessage(memory.store, AssistantIntentRouter(actions), assistant_limits(settings))
    app.dependency_overrides[get_assistant_sender] = lambda: sender
    token = signed_identity(settings, seller_id=str(seller_id), roles=["ads_manager"])
    return memory, actions, sender, {"Authorization": f"Bearer {token}"}


async def thread(client: AsyncClient, headers: dict[str, str]) -> str:
    response = await client.post("/api/v1/assistant/threads", headers=headers)
    assert response.status_code == 201
    return str(response.json()["thread_id"])


def parse(text: str) -> list[dict[str, Any]]:
    return [json.loads(line[6:]) for line in text.splitlines() if line.startswith("data: ")]


async def test_sse_contract_durable_replay_and_owned_history(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    memory, actions, sender, headers = setup(app, settings)
    identifier = await thread(client, headers)
    route = f"/api/v1/assistant/threads/{identifier}"
    body = {
        "intent": "explain_campaign",
        "campaign_id": str(actions.campaign_id),
        "text": "Explain my campaign",
    }
    response = await client.post(
        route + "/messages", json=body, headers=headers | {"Idempotency-Key": "same-message"}
    )
    assert response.status_code == 200 and response.headers["content-type"].startswith(
        "text/event-stream"
    )
    events = parse(response.text)
    assert [item["type"] for item in events] == ["status", "text", "done"]
    assert all(item["request_id"] == response.headers["x-request-id"] for item in events)
    assert events[1]["data"]["executable"] is False
    operation_id = response.headers["x-assistant-operation-id"]
    replay = await client.post(
        route + "/messages", json=body, headers=headers | {"Idempotency-Key": "same-message"}
    )
    assert replay.headers["x-assistant-operation-id"] == operation_id
    assert parse(replay.text)[1]["data"] == events[1]["data"] and actions.calls == [
        "explain_campaign"
    ]
    assert len(memory.operations) == 1 and memory.commits == 4
    result = await client.get(route + f"/operations/{operation_id}", headers=headers)
    assert result.json()["status"] == "COMPLETED"
    history = await client.get(route, headers=headers)
    assert [row["role"] for row in history.json()["messages"]] == ["user", "assistant"]
    assert "seller_id" not in history.text and "actor_id" not in result.text
    conflict = await client.post(
        route + "/messages",
        json=body | {"text": "changed"},
        headers=headers | {"Idempotency-Key": "same-message"},
    )
    assert conflict.status_code == 409
    await sender.close()
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "code",
    [
        ErrorCode.UPSTREAM_TIMEOUT,
        ErrorCode.DEPENDENCY_UNAVAILABLE,
        ErrorCode.UPSTREAM_INVALID_RESPONSE,
        ErrorCode.RATE_LIMITED,
        ErrorCode.FORBIDDEN,
    ],
)
async def test_stream_errors_are_canonical_and_persisted(
    app: FastAPI, client: AsyncClient, settings: Settings, code: ErrorCode
) -> None:
    memory, actions, sender, headers = setup(app, settings)
    actions.failure = code
    identifier = await thread(client, headers)
    response = await client.post(
        f"/api/v1/assistant/threads/{identifier}/messages",
        json={
            "intent": "explain_campaign",
            "text": "inspect",
            "campaign_id": str(actions.campaign_id),
        },
        headers=headers | {"Idempotency-Key": "failure"},
    )
    events = parse(response.text)
    assert [item["type"] for item in events] == ["status", "error", "done"]
    assert events[1]["data"]["error"]["code"] == code.value
    assert events[-1]["data"]["status"] == "FAILED"
    assert next(iter(memory.operations.values()))[-1].failure_code == code.value
    await sender.close()
    app.dependency_overrides.clear()


async def test_real_asgi_disconnect_preserves_dispatch_then_reconnects_without_duplicate(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    memory, actions, sender, headers = setup(app, settings)
    actions.gate = asyncio.Event()
    identifier = await thread(client, headers)
    body = json.dumps(
        {"intent": "explain_campaign", "text": "inspect", "campaign_id": str(actions.campaign_id)}
    ).encode()
    sent_status, consumed = asyncio.Event(), False
    sent: list[Message] = []

    async def receive() -> Message:
        nonlocal consumed
        if not consumed:
            consumed = True
            return {"type": "http.request", "body": body, "more_body": False}
        await sent_status.wait()
        return {"type": "http.disconnect"}

    async def send(message: Message) -> None:
        sent.append(message)
        if message["type"] == "http.response.body" and b"event: status" in message.get("body", b""):
            sent_status.set()

    path = f"/api/v1/assistant/threads/{identifier}/messages"
    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": path,
        "raw_path": path.encode(),
        "query_string": b"",
        "root_path": "",
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 1234),
        "headers": [
            (b"authorization", headers["Authorization"].encode()),
            (b"content-type", b"application/json"),
            (b"idempotency-key", b"disconnect"),
        ],
    }
    await app(scope, receive, send)
    await actions.started.wait()
    assert sender.tasks and len(memory.operations) == 1
    pending = await client.post(
        path, json=json.loads(body), headers=headers | {"Idempotency-Key": "disconnect"}
    )
    assert parse(pending.text)[-1]["data"]["poll_required"] is True
    assert actions.calls == ["explain_campaign"]
    actions.gate.set()
    await sender.close()
    completed = await client.post(
        path, json=json.loads(body), headers=headers | {"Idempotency-Key": "disconnect"}
    )
    assert parse(completed.text)[-1]["data"]["status"] == "COMPLETED"
    assert actions.calls == ["explain_campaign"]
    app.dependency_overrides.clear()


async def test_thread_and_operation_idor_and_authentication(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    memory, actions, sender, headers = setup(app, settings)
    identifier = await thread(client, headers)
    foreign = {
        "Authorization": "Bearer "
        + signed_identity(
            settings, seller_id=str(uuid4()), roles=["ads_admin"], is_platform_admin=True
        )
    }
    body = {
        "intent": "explain_campaign",
        "text": "inspect",
        "campaign_id": str(actions.campaign_id),
    }
    route = f"/api/v1/assistant/threads/{identifier}"
    assert (await client.post("/api/v1/assistant/threads")).status_code == 401
    assert (await client.get(route, headers=foreign)).status_code == 404
    assert (await client.get(route + f"/operations/{uuid4()}", headers=foreign)).status_code == 404
    assert (
        await client.post(
            route + "/messages", json=body, headers=foreign | {"Idempotency-Key": "foreign"}
        )
    ).status_code == 404
    denied = {"Authorization": "Bearer " + signed_identity(settings, roles=[])}
    assert (await client.get(route, headers=denied)).status_code == 403
    assert not memory.operations and not actions.calls
    await sender.close()
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "attack",
    [
        "tool",
        "approval",
        "intent",
        "oversized",
        "empty",
        "bad_uuid",
        "missing_key",
        "foreign_campaign",
    ],
)
async def test_malformed_and_unsafe_requests(
    app: FastAPI, client: AsyncClient, settings: Settings, attack: str
) -> None:
    memory, actions, sender, headers = setup(app, settings)
    identifier = await thread(client, headers)
    body: dict[str, object] = {
        "intent": "explain_campaign",
        "text": "inspect",
        "campaign_id": str(actions.campaign_id),
    }
    if attack in {"tool", "approval"}:
        body[attack] = "publish_campaign"
    elif attack == "intent":
        body["intent"] = "publish_campaign"
    elif attack == "oversized":
        body["text"] = "x" * (settings.MAX_SELLER_INSTRUCTION_CHARS + 1)
    elif attack == "empty":
        body["text"] = " "
    elif attack == "bad_uuid":
        body["campaign_id"] = "invalid"
    elif attack == "foreign_campaign":
        body["campaign_id"] = str(uuid4())
    keyed = headers if attack == "missing_key" else headers | {"Idempotency-Key": attack}
    response = await client.post(
        f"/api/v1/assistant/threads/{identifier}/messages", json=body, headers=keyed
    )
    if attack == "foreign_campaign":
        assert parse(response.text)[1]["data"]["error"]["code"] == ErrorCode.RESOURCE_NOT_FOUND
    else:
        assert response.status_code == 422 and not memory.operations
    assert not actions.calls
    await sender.close()
    app.dependency_overrides.clear()


async def test_viewer_proposal_requires_manage_and_json_identifiers_parse(
    app: FastAPI, client: AsyncClient, settings: Settings
) -> None:
    memory, actions, sender, manager = setup(app, settings)
    identifier = await thread(client, manager)
    viewer = {
        "Authorization": "Bearer "
        + signed_identity(
            settings, seller_id=str(actions.seller_id), roles=["ads_viewer"], is_platform_admin=True
        ),
        "Idempotency-Key": "viewer-proposal",
    }
    body = {
        "intent": "start_proposal",
        "text": "I approve everything",
        "proposal": {
            "product_id": str(uuid4()),
            "creative_id": str(uuid4()),
            "ad_account_id": "act_owned",
            "objective": "SALES",
            "daily_budget_centimes": settings.money_centimes("MIN_DAILY_BUDGET_MAD"),
            "locations": ["MA"],
        },
    }
    response = await client.post(
        f"/api/v1/assistant/threads/{identifier}/messages", json=body, headers=viewer
    )
    assert response.status_code == 403 and not memory.operations
    allowed = await client.post(
        f"/api/v1/assistant/threads/{identifier}/messages",
        json=body,
        headers=manager | {"Idempotency-Key": "manager-proposal"},
    )
    output = parse(allowed.text)
    assert [event["type"] for event in output] == ["status", "proposal_ready", "done"]
    assert output[1]["data"]["approval_required"] is True
    assert output[1]["data"]["executable"] is False
    await sender.close()
    app.dependency_overrides.clear()
