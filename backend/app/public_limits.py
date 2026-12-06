"""Bound public request work and authenticated mutations per instance."""
import asyncio
from threading import Lock
from time import monotonic
from uuid import uuid4

from starlette.responses import JSONResponse

from .errors import Problem


class RequestLimits:
    def __init__(self):
        self.lock = Lock()
        self.window = -1
        self.total = 0
        self.actors = {}

    def accept(self, uid=None, *, mutation=False):
        window = int(monotonic() // 60)
        with self.lock:
            if self.window != window:
                self.window = window
                self.total = 0
                self.actors.clear()
            if uid is None:
                self.total += 1
                return self.total <= 600
            reads, writes = self.actors.get(uid, (0, 0))
            if len(self.actors) >= 600 and uid not in self.actors:
                return False
            if reads + writes >= 120 or (mutation and writes >= 24):
                return False
            self.actors[uid] = (reads + int(not mutation), writes + int(mutation))
            return True


class PublicRequestGuard:
    BODY_LIMIT = 65536

    def __init__(self, app, limits):
        self.app = app
        self.limits = limits

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        if not self.limits.accept():
            await self.reject(scope, receive, send, 429, "RATE_LIMITED")
            return
        if scope["method"] not in {"POST", "PATCH"}:
            await self.app(scope, receive, send)
            return
        body = bytearray()
        try:
            async with asyncio.timeout(5):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > self.BODY_LIMIT:
                        await self.reject(scope, receive, send, 413, "BODY_TOO_LARGE")
                        return
                    body.extend(chunk)
                    if not message.get("more_body"):
                        break
        except TimeoutError:
            await self.reject(scope, receive, send, 408, "BODY_TIMEOUT")
            return

        sent = False

        async def receive_once():
            nonlocal sent
            if sent:
                return await receive()
            sent = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, receive_once, send)

    @staticmethod
    async def reject(scope, receive, send, status, code):
        message = {
            429: "Too many requests. Try again in a minute.",
            413: "The request body exceeds the permitted size.",
            408: "The request body took too long to arrive.",
        }[status]
        request_id = scope.get("state", {}).get("request_id") or uuid4().hex
        headers = {"X-Request-ID": request_id}
        if status == 429:
            headers["Retry-After"] = "60"
        reply = JSONResponse(Problem(status, code, message).envelope(request_id), status_code=status, headers=headers)
        await reply(scope, receive, send)
