import time
import logging
from fastapi import Request

logger = logging.getLogger(__name__)


class LoggingMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            start = time.time()
            method = scope.get("method", "")
            path = scope.get("path", "")

            async def send_wrapper(message):
                if message["type"] == "http.response.start":
                    elapsed = (time.time() - start) * 1000
                    status = message.get("status", 0)
                    logger.info(f"{method} {path} -> {status} ({elapsed:.1f}ms)")
                await send(message)

            await self.app(scope, receive, send_wrapper)
        else:
            await self.app(scope, receive, send)
