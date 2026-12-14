"""FastAPI application entry point."""

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from nlgcp_api.config import settings
from nlgcp_api.v1_router import v1_router

LOOPBACK_DASHBOARD_ORIGINS = [
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:13000",
    "http://localhost:13000",
]

logger = logging.getLogger("nlgcp_api")


def _configured_origins() -> list[str]:
    origins = list(LOOPBACK_DASHBOARD_ORIGINS)
    if settings.cors_origins:
        for item in settings.cors_origins.split(","):
            candidate = item.strip().rstrip("/")
            # Wildcards are refused: a staging deployment must name its origin.
            if candidate and candidate != "*" and candidate not in origins:
                origins.append(candidate)
    return origins


def _configure_logging() -> None:
    logging.basicConfig(
        level=getattr(logging, settings.log_level.upper(), logging.INFO),
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )


_configure_logging()

@asynccontextmanager
async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
    """Attach supervised runtime managers at startup; detach at shutdown.

    Attachment failures are recorded in runtime_status (DEGRADED), never
    fatal to the read-only catalogue — the API must keep serving honestly.
    Import is deferred so source-only runs without the correction-service
    closure still start (runtime simply reports NOT_ATTACHED).
    """
    try:
        from nlgcp_api.runtime import supervisor

        supervisor.attach()
    except Exception:  # pragma: no cover - attach() itself is fail-closed
        logger.warning("runtime attach raised at startup", exc_info=True)
    try:
        yield
    finally:
        try:
            from nlgcp_api.runtime import supervisor

            supervisor.detach()
        except Exception:  # pragma: no cover
            logger.warning("runtime detach raised at shutdown", exc_info=True)


app = FastAPI(title="NLGCP API", version="0.1.0", lifespan=_lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_configured_origins(),
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept"],
)


@app.middleware("http")
async def _request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
    request_id = request.headers.get("X-Request-Id") or uuid.uuid4().hex[:16]
    response = await call_next(request)
    response.headers["X-Request-Id"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    logger.info(
        "request method=%s path=%s status=%s request_id=%s",
        request.method,
        request.url.path,
        response.status_code,
        request_id,
    )
    return response


@app.exception_handler(Exception)
async def _unhandled_exception(request: Request, exc: Exception) -> JSONResponse:
    # Generic detail only: exception text may contain paths or DSN fragments.
    logger.exception("unhandled error path=%s", request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


app.include_router(v1_router)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    """Return process liveness without asserting dependency health."""
    return {"status": "ok", "service": settings.service_name}
