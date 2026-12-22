"""Local per-worker limits. No request content, addresses or bearer tokens in telemetry."""
import json
import logging
from collections import OrderedDict, deque
from threading import Lock
from time import monotonic

from starlette.responses import JSONResponse
from opentelemetry import trace

log = logging.getLogger("supportiq.requests")
tracer = trace.get_tracer("supportiq")


class RateWindow:
    def __init__(self, limit, seconds=60, capacity=4096):
        self.limit = limit
        self.seconds = seconds
        self.capacity = capacity
        self.entries = OrderedDict()
        self.lock = Lock()

    def allow(self, key, now=None):
        now = monotonic() if now is None else now
        with self.lock:
            while self.entries and next(iter(self.entries.values()))[-1] <= now - self.seconds:
                self.entries.popitem(last=False)
            if key not in self.entries and len(self.entries) >= self.capacity:
                return False
            times = self.entries.setdefault(key, deque())
            while times and times[0] <= now - self.seconds:
                times.popleft()
            if len(times) >= self.limit:
                return False
            times.append(now)
            self.entries.move_to_end(key)
            return True


class RequestBoundary:
    def __init__(self, app, limit=120, max_bytes=16384):
        self.app = app
        self.window = RateWindow(limit)
        self.max_bytes = max_bytes

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        client = scope.get("client")
        if not self.window.allow(client[0] if client else "local"):
            response = JSONResponse({"detail": "Request limit reached"}, 429, headers={"Retry-After": "60"})
            return await response(scope, receive, send)
        size = 0
        body = []
        while True:
            event = await receive()
            if event["type"] == "http.disconnect":
                return
            size += len(event.get("body", b""))
            if size > self.max_bytes:
                return await JSONResponse({"detail": "Request too large"}, 413)(scope, receive, send)
            body.append(event.get("body", b""))
            if not event.get("more_body"):
                break
        payload = b"".join(body)
        delivered = False
        async def replay():
            nonlocal delivered
            if delivered:
                return await receive()
            delivered = True
            return {"type": "http.request", "body": payload, "more_body": False}
        started = monotonic()
        status = 500
        async def capture(event):
            nonlocal status
            if event["type"] == "http.response.start":
                status = event["status"]
            await send(event)
        with tracer.start_as_current_span("supportiq.request") as span:
            try:
                await self.app(scope, replay, capture)
            finally:
                route = getattr(scope.get("route"), "path", "unmatched")
                span.set_attribute("http.route", route)
                span.set_attribute("http.response.status_code", status)
                log.info(json.dumps({"route": route, "status": status, "ms": round((monotonic()-started)*1000, 2)}))


class Forbidden(Exception):
    """Authenticated, but not authorized for this operation."""
