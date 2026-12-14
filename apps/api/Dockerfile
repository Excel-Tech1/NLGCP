# syntax=docker/dockerfile:1
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS builder

ENV PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /build

COPY apps/api/pyproject.toml ./
COPY apps/api/requirements.lock ./
COPY apps/api/src/nlgcp_api ./src/nlgcp_api
COPY research/rtcm_generation/src/nlgcp_rtcm_generation ./src/nlgcp_rtcm_generation
COPY research/rtcm_replay/src/nlgcp_rtcm_replay ./src/nlgcp_rtcm_replay
COPY services/correction-service/src/nlgcp_correction_service ./src/nlgcp_correction_service
COPY research/atmospheric_spatial_model/src/nlgcp_atmospheric_model ./src/nlgcp_atmospheric_model
COPY research/gnss_qc/src/nlgcp_gnss_qc ./src/nlgcp_gnss_qc
COPY research/single_base_rtk/src/nlgcp_single_base ./src/nlgcp_single_base
COPY research/vrs_generator/src/nlgcp_vrs ./src/nlgcp_vrs
COPY research/ntrip_ingestion/src/nlgcp_ntrip_ingest ./src/nlgcp_ntrip_ingest
COPY research/hybrid_decision_engine/src/nlgcp_hybrid_decision ./src/nlgcp_hybrid_decision

# WS2 reproducibility: pin the build backend. Unpinned isolated builds broke
# when upstream hatchling/trove-classifiers resolution shifted (2026-12-12);
# install the pinned backend first and build with --no-build-isolation.
RUN pip install --no-cache-dir "hatchling==1.28.0" \
    && pip wheel --no-build-isolation --no-deps --wheel-dir /wheels . \
    && pip wheel --wheel-dir /wheels -r requirements.lock

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-compile --no-index --find-links=/wheels nlgcp-api==0.1.0 \
    && rm -rf /wheels

COPY --chown=65532:65532 docs/research/b04_station_coordinate_catalogue.csv /app/assets/docs/research/
COPY --chown=65532:65532 docs/research/igs20_2024_station_coordinate_catalogue.csv /app/assets/docs/research/
COPY --chown=65532:65532 research/archive/validation/security_findings_register.json /app/assets/research/archive/validation/
COPY --chown=65532:65532 research/archive/experiments /app/assets/research/archive/experiments
COPY --chown=65532:65532 research/archive/datasets /app/assets/research/archive/datasets

ENV NLGCP_API_ASSETS_ROOT=/app/assets

USER 65532:65532
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "nlgcp_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
