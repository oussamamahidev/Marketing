"""HTTP security headers and byte bounds, including chunked ASGI bodies."""

from collections.abc import AsyncIterator

import pytest
from fastapi import FastAPI, Request
from httpx2 import ASGITransport, AsyncClient
from starlette.responses import StreamingResponse
from starlette.types import Message, Scope

from marketing_ai.core.config import Settings
from marketing_ai.main import create_app
from marketing_ai.security.headers import API_HEADERS
from tests.support.rate_limit import MemoryRateLimiter


@pytest.mark.anyio
@pytest.mark.parametrize(
    "path, status",
    [
        ("/health/live", 200),
        ("/_missing", 404),
        ("/api/v1/campaign-proposals", 401),
    ],
)
async def test_security_headers_on_success_and_errors(
    client: AsyncClient, path: str, status: int
) -> None:
    response = await client.get(path)
    assert response.status_code == status
    assert all(response.headers[name] == value for name, value in API_HEADERS.items())
    assert response.headers["x-request-id"]


@pytest.mark.anyio
async def test_outer_unhandled_500_has_safe_headers_and_context(app: FastAPI) -> None:
    @app.get("/_p20/boom")
    async def boom() -> None:
        raise RuntimeError("authorization-cookie-secret-canary")

    async with AsyncClient(
        transport=ASGITransport(app, raise_app_exceptions=False), base_url="http://testserver"
    ) as client:
        response = await client.get("/_p20/boom")
    assert response.status_code == 500
    assert all(response.headers[name] == value for name, value in API_HEADERS.items())
    assert response.json()["request_id"] == response.headers["x-request-id"]
    assert "secret-canary" not in response.text


@pytest.mark.anyio
@pytest.mark.parametrize("offset", [-1, 0, 1])
async def test_body_byte_boundary_before_route(settings: Settings, offset: int) -> None:
    app = create_app(settings, rate_limiter=MemoryRateLimiter(settings))
    invoked: list[int] = []

    @app.post("/_p20/body")
    async def body(request: Request) -> dict[str, int]:
        value = await request.body()
        invoked.append(len(value))
        return {"bytes": len(value)}

    content = b"x" * (settings.MAX_REQUEST_BODY_BYTES + offset)
    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        response = await client.post("/_p20/body", content=content)
    if offset > 0:
        assert response.status_code == 400
        assert response.json()["error"]["code"] == "INVALID_REQUEST"
        assert not invoked
    else:
        assert response.status_code == 200
        assert invoked == [len(content)]


@pytest.mark.anyio
async def test_chunked_actual_bytes_not_character_count(settings: Settings) -> None:
    app = create_app(settings)
    invoked = False

    @app.post("/_p20/body")
    async def body() -> None:
        nonlocal invoked
        invoked = True

    async def chunks() -> AsyncIterator[bytes]:
        yield "é".encode() * (settings.MAX_REQUEST_BODY_BYTES // 2)
        yield b"x"

    async with AsyncClient(transport=ASGITransport(app), base_url="http://testserver") as client:
        response = await client.post("/_p20/body", content=chunks())
    assert response.status_code == 400
    assert not invoked


@pytest.mark.anyio
@pytest.mark.parametrize(
    "headers",
    [
        [(b"content-length", b"bad")],
        [(b"content-length", b"-1")],
        [(b"content-length", b"1"), (b"content-length", b"1")],
        [(b"content-length", b"1")],
        [(b"content-length", b"9" * 5000)],
        [(b"content-encoding", b"gzip")],
        [(b"content-encoding", b"identity"), (b"content-encoding", b"gzip")],
        [(b"transfer-encoding", b"chunked"), (b"content-length", b"2")],
        [(b"transfer-encoding", b"gzip")],
    ],
)
async def test_bad_headers_and_false_lengths_are_rejected_without_route(
    settings: Settings, headers: list[tuple[bytes, bytes]]
) -> None:
    app = create_app(settings)
    scope: Scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": "POST",
        "scheme": "http",
        "path": "/health/live",
        "raw_path": b"/health/live",
        "query_string": b"",
        "headers": headers,
        "server": ("testserver", 80),
        "client": ("127.0.0.1", 1),
    }
    messages: list[Message] = []
    received = False

    async def receive() -> Message:
        nonlocal received
        if received:
            return {"type": "http.disconnect"}
        received = True
        return {"type": "http.request", "body": b"xx", "more_body": False}

    async def send(message: Message) -> None:
        messages.append(message)

    await app(scope, receive, send)
    assert messages[0]["status"] == 400
    assert b"INVALID_REQUEST" in messages[1]["body"]


@pytest.mark.anyio
async def test_sse_headers_keep_streaming_controls(app: FastAPI, client: AsyncClient) -> None:
    @app.get("/_p20/stream")
    async def stream() -> StreamingResponse:
        async def output() -> AsyncIterator[bytes]:
            yield b"data: safe\n\n"

        return StreamingResponse(
            output(), media_type="text/event-stream", headers={"X-Accel-Buffering": "no"}
        )

    response = await client.get("/_p20/stream")
    assert response.status_code == 200
    assert response.text == "data: safe\n\n"
    assert response.headers["cache-control"] == "no-store, no-transform"
    assert response.headers["x-accel-buffering"] == "no"
    assert response.headers["x-content-type-options"] == "nosniff"
