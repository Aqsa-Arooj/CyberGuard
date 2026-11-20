"""Tests the security middleware through the raw ASGI interface using Starlette only
(no FastAPI or httpx needed), so these run even in a minimal environment."""

import asyncio
import json

from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import JSONResponse
from starlette.routing import Route

from app.config import Settings
from app.ratelimit import SlidingWindowLimiter
from app.security import BodyLimitMiddleware, SecurityMiddleware, safe_for_log


def build(limit=3, max_body=1000):
    settings = Settings(max_body_bytes=max_body)
    limiter = SlidingWindowLimiter(limit, 60)

    async def ok(request):
        return JSONResponse({"ok": True})

    async def boom(request):
        return JSONResponse({"ok": True}, status_code=418)

    routes = [Route("/api/v1/health", ok), Route("/api/v1/thing", ok, methods=["GET", "POST"]),
              Route("/docs", ok), Route("/teapot", boom)]
    return Starlette(routes=routes, middleware=[Middleware(SecurityMiddleware, settings=settings, limiter=limiter)])


def call(app, method="GET", path="/api/v1/thing", headers=None, body=b"", ip="1.2.3.4"):
    scope = {
        "type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": method,
        "path": path, "raw_path": path.encode(), "query_string": b"", "scheme": "http",
        "headers": [(k.lower().encode(), v.encode()) for k, v in (headers or {}).items()],
        "client": (ip, 1234), "server": ("test", 80),
    }
    sent = []

    async def receive():
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message):
        sent.append(message)

    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    raw = b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")
    hdrs = {k.decode().lower(): v.decode() for k, v in start["headers"]}
    return start["status"], hdrs, raw


def test_normal_request_passes_and_gets_security_headers():
    status, h, body = call(build())
    assert status == 200 and json.loads(body) == {"ok": True}
    assert h["x-content-type-options"] == "nosniff"
    assert h["x-frame-options"] == "DENY"
    assert h["referrer-policy"] == "no-referrer"
    assert h["cache-control"] == "no-store"
    assert "default-src 'none'" in h["content-security-policy"]


def test_docs_page_does_not_get_the_strict_csp():
    _, h, _ = call(build(), path="/docs")
    assert "content-security-policy" not in h and h["x-content-type-options"] == "nosniff"


def test_error_responses_also_get_headers():
    status, h, _ = call(build(), path="/teapot")
    assert status == 418 and h["x-frame-options"] == "DENY"


def test_rate_limit_returns_429_with_retry_after_and_json_detail():
    app = build(limit=3)
    assert [call(app)[0] for _ in range(3)] == [200, 200, 200]
    status, h, body = call(app)
    assert status == 429 and int(h["retry-after"]) >= 1
    assert "Too many requests" in json.loads(body)["detail"]
    assert h["x-content-type-options"] == "nosniff"


def test_rate_limit_is_per_ip_and_health_is_exempt():
    app = build(limit=1)
    assert call(app, ip="9.9.9.9")[0] == 200
    assert call(app, ip="9.9.9.9")[0] == 429
    assert call(app, ip="8.8.8.8")[0] == 200
    for _ in range(5):
        assert call(app, path="/api/v1/health", ip="9.9.9.9")[0] == 200


def test_oversized_body_is_rejected_before_processing():
    app = build(max_body=100)
    status, _, body = call(app, method="POST", headers={"content-length": "101"}, body=b"x" * 101)
    assert status == 413 and "too large" in json.loads(body)["detail"]
    assert call(app, method="POST", headers={"content-length": "100"}, body=b"x" * 100)[0] == 200


def test_invalid_content_length_is_rejected():
    status, _, _ = call(build(), method="POST", headers={"content-length": "abc"})
    assert status == 400


# ---- chunked body limit (no Content-Length header) ------------------------------------

def call_chunked(app, chunks, path="/echo"):
    scope = {"type": "http", "asgi": {"version": "3.0"}, "http_version": "1.1", "method": "POST", "path": path,
             "raw_path": path.encode(), "query_string": b"", "scheme": "http", "headers": [],
             "client": ("1.2.3.4", 1), "server": ("t", 80)}
    queue = [{"type": "http.request", "body": c, "more_body": i < len(chunks) - 1} for i, c in enumerate(chunks)]
    sent = []

    async def receive():
        return queue.pop(0) if queue else {"type": "http.disconnect"}

    async def send(m):
        sent.append(m)

    asyncio.run(app(scope, receive, send))
    start = next(m for m in sent if m["type"] == "http.response.start")
    return start["status"], b"".join(m.get("body", b"") for m in sent if m["type"] == "http.response.body")


def echo_app(limit):
    async def echo(request):
        return JSONResponse({"length": len(await request.body())})

    return Starlette(routes=[Route("/echo", echo, methods=["POST"])],
                     middleware=[Middleware(BodyLimitMiddleware, max_bytes=limit)])


def test_chunked_body_over_limit_is_rejected_without_content_length():
    status, body = call_chunked(echo_app(100), [b"x" * 60, b"x" * 60])
    assert status == 413 and "too large" in json.loads(body)["detail"]


def test_chunked_body_within_limit_reaches_the_app_intact():
    status, body = call_chunked(echo_app(100), [b"x" * 40, b"y" * 40, b"z" * 20])
    assert status == 200 and json.loads(body) == {"length": 100}


def test_body_limit_rejects_declared_oversize_and_bad_header():
    app = echo_app(100)
    assert call(app, "POST", "/echo", {"content-length": "5000"}, b"x" * 10)[0] == 413
    assert call(app, "POST", "/echo", {"content-length": "abc"}, b"")[0] == 400


# ---- log safety and HSTS ---------------------------------------------------------------

def test_log_forging_characters_are_removed():
    assert safe_for_log("/a\nFORGED 200 ok\r\x1b[31m") == "/a?FORGED 200 ok??[31m"
    assert len(safe_for_log("/" + "a" * 1000)) == 200


def test_crafted_path_cannot_inject_log_lines(caplog):
    import logging

    with caplog.at_level(logging.INFO, logger="cyberguard.access"):
        call(build(), path="/api/v1/x\nFAKE LOG LINE")
    assert all("\n" not in r.getMessage() for r in caplog.records)


def test_hsts_only_in_production():
    def run(env):
        app = Starlette(routes=[Route("/api/v1/thing", lambda r: JSONResponse({}))],
                        middleware=[Middleware(SecurityMiddleware, settings=Settings(env=env), limiter=SlidingWindowLimiter(9, 60))])
        return call(app)[1]

    assert "strict-transport-security" not in run("development")
    assert "max-age=31536000" in run("production")["strict-transport-security"]
