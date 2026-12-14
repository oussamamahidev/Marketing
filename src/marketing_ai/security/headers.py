"""Bound HTTP bodies and browser origins before route execution.

Pure ASGI preserves SSE streaming and cancellation. Owns API response headers,
not authentication, proxy TLS policy or frontend document CSP. Tested by P20.
"""

from collections.abc import Mapping

from starlette.datastructures import Headers, MutableHeaders
from starlette.requests import Request
from starlette.types import ASGIApp, Message, Receive, Scope, Send

from marketing_ai.api.error_handlers import error_response
from marketing_ai.core.errors import ApplicationError, ErrorCode

API_HEADERS: Mapping[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
}
CORS_METHODS = ("GET", "HEAD", "POST", "PUT", "PATCH", "DELETE", "OPTIONS")
CORS_HEADERS = (
    "Authorization",
    "Content-Type",
    "Idempotency-Key",
    "X-Request-ID",
    "X-Correlation-ID",
)
CORS_EXPOSE_HEADERS = ("X-Request-ID", "X-Correlation-ID", "X-Assistant-Operation-ID")


class SecurityMiddleware:
    def __init__(
        self, app: ASGIApp, *, max_body_bytes: int, allowed_origins: tuple[str, ...]
    ) -> None:
        if type(max_body_bytes) is not int or max_body_bytes <= 0:
            raise ValueError("An explicit positive request body limit is required")
        self.app = app
        self.max_body_bytes = max_body_bytes
        self.allowed_origins = frozenset(allowed_origins)

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = Headers(scope=scope)

        async def secure_send(message: Message) -> None:
            if message["type"] == "http.response.start":
                outgoing = MutableHeaders(scope=message)
                for name, value in API_HEADERS.items():
                    outgoing[name] = value
                if outgoing.get("content-type", "").startswith("text/event-stream"):
                    outgoing["Cache-Control"] = "no-store, no-transform"
            await send(message)

        async def reject(code: ErrorCode) -> None:
            response = error_response(Request(scope), ApplicationError(code))
            await response(scope, receive, secure_send)

        origins = headers.getlist("origin")
        if origins and (len(origins) != 1 or origins[0] not in self.allowed_origins):
            await reject(ErrorCode.FORBIDDEN)
            return
        lengths = headers.getlist("content-length")
        transfers = headers.getlist("transfer-encoding")
        if transfers and (lengths or len(transfers) != 1 or transfers[0].lower() != "chunked"):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        if lengths and (len(lengths) != 1 or not lengths[0].isascii() or not lengths[0].isdigit()):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        if lengths:
            declared = lengths[0].lstrip("0") or "0"
            maximum = str(self.max_body_bytes)
            if len(declared) > len(maximum) or (
                len(declared) == len(maximum) and declared > maximum
            ):
                await reject(ErrorCode.INVALID_REQUEST)
                return
        encodings = headers.getlist("content-encoding")
        if len(encodings) > 1 or (encodings and encodings[0].lower() != "identity"):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        # Preflight is answered by CORS middleware, without draining a body.
        if (
            scope["method"] == "OPTIONS"
            and origins
            and headers.get("access-control-request-method")
        ):
            methods = headers.getlist("access-control-request-method")
            requested_headers = headers.getlist("access-control-request-headers")
            allowed_headers = {name.lower() for name in CORS_HEADERS} | {
                "accept",
                "accept-language",
                "content-language",
            }
            if (
                len(methods) != 1
                or methods[0] not in CORS_METHODS
                or len(requested_headers) > 1
                or any(
                    value.strip().lower() not in allowed_headers
                    for value in (requested_headers[0].split(",") if requested_headers else [])
                )
            ):
                await reject(ErrorCode.FORBIDDEN)
                return
            await self.app(scope, receive, secure_send)
            return
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                continue
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > self.max_body_bytes:
                await reject(ErrorCode.INVALID_REQUEST)
                return
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        if lengths and int(lengths[0].lstrip("0") or "0") != len(body):
            await reject(ErrorCode.INVALID_REQUEST)
            return
        supplied = False

        async def bounded_receive() -> Message:
            nonlocal supplied
            if supplied:
                return await receive()
            supplied = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, bounded_receive, secure_send)
