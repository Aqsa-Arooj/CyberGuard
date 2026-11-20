"""Security middleware: request size limit, rate limiting, security headers, safe logging."""

import logging
import re
import time

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from .config import Settings
from .ratelimit import SlidingWindowLimiter

log = logging.getLogger("cyberguard.access")

RATE_LIMIT_EXEMPT = {"/api/v1/health"}
DOC_PATHS = ("/docs", "/redoc", "/openapi.json")

BASE_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Cache-Control": "no-store",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
}
# Strict policy for the JSON API. The interactive docs page needs scripts, so it is excluded.
API_CSP = "default-src 'none'; frame-ancestors 'none'"
HSTS = "max-age=31536000; includeSubDomains"


def apply_headers(response, path: str, hsts: bool = False) -> None:
    for key, value in BASE_HEADERS.items():
        response.headers[key] = value
    if hsts:
        response.headers["Strict-Transport-Security"] = HSTS
    if not path.startswith(DOC_PATHS):
        response.headers["Content-Security-Policy"] = API_CSP


def safe_for_log(text: str, limit: int = 200) -> str:
    """Replace control and non-ASCII characters so a crafted URL cannot forge log lines."""
    return re.sub(r"[^\x20-\x7e]", "?", text)[:limit]


class BodyLimitMiddleware:
    """Reads the request body (at most max_bytes) before the app sees it.

    This also stops chunked uploads, which have no Content-Length header. Buffering is fine
    because the limit is small (default 16 KB).
    """

    def __init__(self, app, max_bytes: int, hsts: bool = False):
        self.app = app
        self.max_bytes = max_bytes
        self.hsts = hsts

    async def _reject(self, scope, receive, send, status: int, detail: str):
        response = JSONResponse({"detail": detail}, status_code=status)
        apply_headers(response, scope.get("path", ""), self.hsts)
        await response(scope, receive, send)

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        declared = dict(scope["headers"]).get(b"content-length")
        if declared is not None:
            try:
                too_big = int(declared) > self.max_bytes
            except ValueError:
                await self._reject(scope, receive, send, 400, "Invalid Content-Length header.")
                return
            if too_big:
                await self._reject(scope, receive, send, 413, "Request body is too large.")
                return

        chunks: list[bytes] = []
        total = 0
        while True:
            message = await receive()
            if message["type"] != "http.request":  # client disconnected
                return
            body = message.get("body", b"")
            total += len(body)
            if total > self.max_bytes:
                await self._reject(scope, receive, send, 413, "Request body is too large.")
                return
            chunks.append(body)
            if not message.get("more_body", False):
                break

        replayed = False

        async def replay():
            nonlocal replayed
            if not replayed:
                replayed = True
                return {"type": "http.request", "body": b"".join(chunks), "more_body": False}
            return await receive()

        await self.app(scope, replay, send)


class SecurityMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, settings: Settings, limiter: SlidingWindowLimiter):
        super().__init__(app)
        self.settings = settings
        self.limiter = limiter
        self.hsts = settings.env == "production"

    def _reject(self, status: int, detail: str, path: str, headers: dict | None = None):
        response = JSONResponse({"detail": detail}, status_code=status, headers=headers)
        apply_headers(response, path, self.hsts)
        return response

    async def dispatch(self, request, call_next):
        started = time.perf_counter()
        path = request.url.path
        shown = safe_for_log(path)

        length = request.headers.get("content-length")
        if length is not None:
            try:
                size = int(length)
            except ValueError:
                return self._reject(400, "Invalid Content-Length header.", path)
            if size > self.settings.max_body_bytes:
                return self._reject(413, "Request body is too large.", path)

        if request.method != "OPTIONS" and path not in RATE_LIMIT_EXEMPT:
            client_ip = request.client.host if request.client else "unknown"
            allowed, retry_after = self.limiter.check(client_ip)
            if not allowed:
                log.warning("rate limit hit: %s %s", request.method, shown)
                return self._reject(
                    429, "Too many requests. Please wait and try again.", path,
                    headers={"Retry-After": str(retry_after)},
                )

        response = await call_next(request)
        apply_headers(response, path, self.hsts)

        # Log method, path, status and time only. Never query strings, bodies or tokens.
        log.info("%s %s -> %s (%.0f ms)", request.method, shown, response.status_code,
                 (time.perf_counter() - started) * 1000)
        return response
