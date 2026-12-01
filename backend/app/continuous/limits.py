import asyncio

from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send


class RepositoryBodyLimit:
    def __init__(self, app: ASGIApp, maximum: int = 8_000_000) -> None:
        self.app = app
        self.maximum = maximum

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or not scope["path"].startswith("/api/v1/repositories")
            or scope["method"] not in {"POST", "PATCH"}
        ):
            await self.app(scope, receive, send)
            return
        content = bytearray()
        try:
            async with asyncio.timeout(30):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(content) + len(chunk) > self.maximum:
                        await JSONResponse(
                            {"detail": "Request exceeds the 8 MB limit"},
                            status_code=413,
                        )(scope, receive, send)
                        return
                    content.extend(chunk)
                    if not message.get("more_body", False):
                        break
        except TimeoutError:
            await JSONResponse({"detail": "Request upload timed out"}, status_code=408)(
                scope, receive, send
            )
            return
        delivered = False

        async def body() -> dict:
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": bytes(content), "more_body": False}

        await self.app(scope, body, send)
