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

# Supervisor-workflow RTKLIB builder (ADR-014 container provenance model):
# clone upstream RTKLIB pinned by commit (tag v2.4.2-p13) and build with the
# stock gcc makefiles (no LAPACK, as upstream defaults). The resulting
# binaries are copied into the runtime stage; their SHA-256s are recorded in
# /app/rtklib-binaries.sha256 and in every processing manifest. Container
# binaries are NOT expected to match the host-recorded Phase 1 hashes.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS rtklib-builder

ARG RTKLIB_COMMIT=71db0ffa0d9735697c6adfd06fdf766d0e5ce807

RUN apt-get update \
    && apt-get install -y --no-install-recommends git gcc libc6-dev make ca-certificates \
    && git clone https://github.com/tomojitakasu/RTKLIB /src/rtklib \
    && git -C /src/rtklib checkout ${RTKLIB_COMMIT} \
    && make -C /src/rtklib/app/rnx2rtkp/gcc \
    && make -C /src/rtklib/app/convbin/gcc \
    && make -C /src/rtklib/app/str2str/gcc \
    && make -C /src/rtklib/app/rtkrcv/gcc

# CRX2RNX builder: RNXCMP/CRX2RNX 4.2.0 source tarball from GSI (upstream
# publisher), pinned by SHA-256 of the tarball itself. Built here from
# source (crx2rnx.c only); the resulting binary SHA-256 is recorded in
# /app/rtklib-binaries.sha256. Built output was verified byte-identical to
# the host-recorded CRX2RNX 4.2.0 (450dc590…) on a real 2024 Hatanaka file
# before this pin was adopted. Licence: GSI website terms
# (use/modification/redistribution with citation; see RNXCMP LICENSE.txt in
# the tarball) — cite Hatanaka (2008). Separate stage so the RTKLIB layer
# cache above is unaffected.
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS crx-builder

ARG RNXCMP_TARBALL_SHA256=9a452d2908a27c5b3152cc424e048847221c065e97f6b1f1a585c7b0c34fbace

RUN apt-get update \
    && apt-get install -y --no-install-recommends gcc libc6-dev curl ca-certificates \
    && curl -fsSL -o /tmp/RNXCMP_4.2.0_src.tar.gz https://terras.gsi.go.jp/ja/crx2rnx/RNXCMP_4.2.0_src.tar.gz \
    && echo "${RNXCMP_TARBALL_SHA256}  /tmp/RNXCMP_4.2.0_src.tar.gz" | sha256sum -c - \
    && mkdir -p /src && tar -xzf /tmp/RNXCMP_4.2.0_src.tar.gz -C /src \
    && gcc -O2 -o /src/CRX2RNX /src/RNXCMP_4.2.0_src/source/crx2rnx.c -lm

FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016 AS runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    NLGCP_RTKLIB_CONTAINER_PROVENANCE=1

WORKDIR /app

COPY --from=builder /wheels /wheels
RUN pip install --no-cache-dir --no-compile --no-index --find-links=/wheels nlgcp-api==0.1.0 \
    && rm -rf /wheels

# RTKLIB binaries + CRX2RNX (source-pinned builds above) + `uncompress`
# (ncompress) for Unix-compressed .Z staging. CRX2RNX enables Hatanaka
# .24D.Z inputs (2024 dataset) in-container; previously this required a
# host mount. All five binary SHA-256s are recorded in
# /app/rtklib-binaries.sha256 (CRX2RNX source tarball pin:
# RNXCMP_4.2.0_src.tar.gz SHA-256 9a452d29…, GSI; cite Hatanaka 2008).
COPY --from=rtklib-builder /src/rtklib/app/rnx2rtkp/gcc/rnx2rtkp /usr/local/bin/rnx2rtkp
COPY --from=rtklib-builder /src/rtklib/app/convbin/gcc/convbin /usr/local/bin/convbin
COPY --from=rtklib-builder /src/rtklib/app/str2str/gcc/str2str /usr/local/bin/str2str
COPY --from=rtklib-builder /src/rtklib/app/rtkrcv/gcc/rtkrcv /usr/local/bin/rtkrcv
COPY --from=crx-builder /src/CRX2RNX /usr/local/bin/CRX2RNX
RUN apt-get update \
    && apt-get install -y --no-install-recommends ncompress \
    && rm -rf /var/lib/apt/lists/* \
    && sha256sum /usr/local/bin/rnx2rtkp /usr/local/bin/convbin /usr/local/bin/str2str /usr/local/bin/rtkrcv /usr/local/bin/CRX2RNX > /app/rtklib-binaries.sha256 \
    && chmod 0555 /usr/local/bin/rnx2rtkp /usr/local/bin/convbin /usr/local/bin/str2str /usr/local/bin/rtkrcv /usr/local/bin/CRX2RNX

COPY --chown=65532:65532 docs/research/b04_station_coordinate_catalogue.csv /app/assets/docs/research/
COPY --chown=65532:65532 docs/research/igs20_2024_station_coordinate_catalogue.csv /app/assets/docs/research/
COPY --chown=65532:65532 research/archive/validation/security_findings_register.json /app/assets/research/archive/validation/
COPY --chown=65532:65532 research/archive/experiments /app/assets/research/archive/experiments
COPY --chown=65532:65532 research/archive/datasets /app/assets/research/archive/datasets
COPY --chown=65532:65532 research/gnss_qc/config/qc-profiles-v1.0.json /app/assets/config/qc-profiles-v1.0.json

ENV NLGCP_API_ASSETS_ROOT=/app/assets

USER 65532:65532
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=5s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["uvicorn", "nlgcp_api.main:app", "--host", "0.0.0.0", "--port", "8000"]
