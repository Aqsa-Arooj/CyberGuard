"""FastAPI application factory."""

import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import Settings, load_settings
from .database import init_db
from .ratelimit import SlidingWindowLimiter
from .routers import health, history, urls
from .security import BodyLimitMiddleware, SecurityMiddleware, apply_headers, safe_for_log

log = logging.getLogger("cyberguard")

DESCRIPTION = """
Defensive security API for the CyberGuard learning project.

* No accounts. Clients identify themselves with an anonymous random token (`X-Client-Token`).
* Passwords and file contents are **never** accepted or stored.
* URLs are analyzed as text only. The server never visits them.
"""


def _friendly_validation_message(exc: RequestValidationError) -> str:
    parts = []
    for err in exc.errors()[:5]:
        where = ".".join(str(p) for p in err.get("loc", ()) if p not in ("body", "query", "path", "header"))
        message = str(err.get("msg", "invalid value")).removeprefix("Value error, ")
        parts.append(f"{where}: {message}" if where else message)
    return "Invalid request. " + "; ".join(parts)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    logging.basicConfig(level=settings.log_level, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    init_db(settings.database_path)

    docs = settings.docs_enabled
    hsts = settings.env == "production"
    app = FastAPI(
        title="CyberGuard API",
        version=health.API_VERSION,
        description=DESCRIPTION,
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
    )
    app.state.settings = settings

    limiter = SlidingWindowLimiter(settings.rate_limit_requests, settings.rate_limit_window_seconds)
    app.add_middleware(SecurityMiddleware, settings=settings, limiter=limiter)
    app.add_middleware(BodyLimitMiddleware, max_bytes=settings.max_body_bytes, hsts=hsts)
    # Added last = outermost, so rejected requests (429, 413) still carry CORS headers.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Client-Token"],
        allow_credentials=False,
        max_age=600,
    )

    @app.exception_handler(RequestValidationError)
    async def validation_handler(request: Request, exc: RequestValidationError):
        response = JSONResponse({"detail": _friendly_validation_message(exc)}, status_code=422)
        apply_headers(response, request.url.path, hsts)
        return response

    @app.exception_handler(Exception)
    async def unexpected_handler(request: Request, exc: Exception):
        # Details go to the server log only. The client gets a generic message.
        log.error("Unhandled error on %s %s", request.method, safe_for_log(request.url.path), exc_info=exc)
        response = JSONResponse({"detail": "Internal server error."}, status_code=500)
        apply_headers(response, request.url.path, hsts)
        return response

    app.include_router(health.router, prefix="/api/v1")
    app.include_router(urls.router, prefix="/api/v1")
    app.include_router(history.router, prefix="/api/v1")
    return app
