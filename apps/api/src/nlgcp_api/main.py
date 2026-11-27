"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from nlgcp_api.config import settings
from nlgcp_api.v1_router import v1_router

LOOPBACK_DASHBOARD_ORIGINS = [
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    "http://127.0.0.1:13000",
    "http://localhost:13000",
]

app = FastAPI(title="NLGCP API", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=LOOPBACK_DASHBOARD_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET"],
    allow_headers=["Accept"],
)
app.include_router(v1_router)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    """Return process liveness without asserting dependency health."""
    return {"status": "ok", "service": settings.service_name}
