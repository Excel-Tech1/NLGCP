"""Read-only Version 1 Control-Plane API Router (Milestone B-08).

Implements the 10 read-only ``/api/v1`` endpoints documented in the Day 7
Backend Architecture Audit while strictly observing:
- ADR-007: Control plane stays strictly separate from real-time RTCM streams
  (no correction frames transit HTTP per epoch);
- ADR-011: Fail-closed integrity & honest scientific-readiness reporting
  (``OPERATIONAL_APPROVED`` remains ``FORBIDDEN``; transport/process health is
  never conflated with scientific validity);
- Zero secret or credential exposure in any endpoint payload.
"""

from __future__ import annotations

import csv
import json
import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Header, HTTPException, Query, Request
from fastapi.responses import FileResponse
from nlgcp_rtcm_generation.registry import MessageFamilyRegistry

from nlgcp_api.assets import (
    B04_STATION_CATALOGUE,
    DATASETS_DIR,
    EXPERIMENTS_DIR,
    IGS20_STATION_CATALOGUE,
    SECURITY_FINDINGS_REGISTER,
    AssetUnavailableError,
    list_asset_jsons,
    require_asset,
)
from nlgcp_api.config import resolve_data_root, settings
from nlgcp_api.infrastructure import infrastructure_status

_HISTORICAL_REPLAY_CLASSIFICATION = "HISTORICAL_REPLAY"
_HISTORICAL_REPLAY_SAFETY_NOTICE = "HISTORICAL DATA REPLAY — NOT LIVE CORS"
_GNSS_PROCESSING_CLASSIFICATION = "GNSS_PROCESSING"
_GENERATED_CORRECTIONS_CLASSIFICATION = "GENERATED_CORRECTIONS"
_GNSS_PROCESSING_SAFETY_NOTICE = (
    "HISTORICAL GNSS PROCESSING — RESEARCH VALIDATION ONLY (NOT LIVE CORS)"
)
_FALLBACK_RAW_GNSS_DATASETS: tuple[dict[str, Any], ...] = (
    {
        "dataset_id": "2011-12-05_igs08_raw_nignet",
        "label": "2011-12-05 (IGS08, DOY 339) — Nigerian NIGNET Raw RINEX 2.11",
        "observation_date": "2011-12-05",
        "year": 2011,
        "doy": 339,
        "reference_frame": "IGS08",
        "coordinate_epoch": "2011.93149",
        "archive_dataset_id": "NLGCP-DATA-2011-001",
        "nav_file_name": "brdc3390.11n.Z",
        "nav_rinex_version": "2.10",
        "constellations_supported": ["G"],
        "frequencies_supported": ["L1", "L2"],
        "default_reference_station": "CGGT",
        "default_secondary_station": "OSGF",
        "stations": [],
        "scientific_notice": (
            "Authentic 2011-12-05 Nigerian NIGNET RINEX 2.11 archive (B-04 IGS08). "
            "Research validation only; not live CORS."
        ),
        "synthetic_data": False,
    },
    {
        "dataset_id": "2024-01-26_igs20_raw_nignet",
        "label": "2024-01-26 (IGS20, DOY 026) — Nigerian NIGNET Raw RINEX 2.11 (Hatanaka)",
        "observation_date": "2024-01-26",
        "year": 2024,
        "doy": 26,
        "reference_frame": "IGS20",
        "coordinate_epoch": "2024.070",
        "archive_dataset_id": "NLGCP-DATA-2024-001",
        "nav_file_name": "BRDC00IGS_R_20240260000_01D_MN.rnx.gz",
        "nav_rinex_version": "3.04",
        "constellations_supported": ["G"],
        "frequencies_supported": ["L1", "L2"],
        "default_reference_station": "EKAK00NGA",
        "default_secondary_station": "PHRI00NGA",
        "stations": [],
        "scientific_notice": (
            "Authentic 2024-01-26 Nigerian NIGNET raw Hatanaka RINEX 2.11 archive "
            "(PRIDE PPP-AR IGS20). Research validation only; operational VRS blocked."
        ),
        "synthetic_data": False,
    },
)
_FALLBACK_HISTORICAL_DATASETS: tuple[dict[str, Any], ...] = (
    {
        "dataset_id": "2011-12-05_igs08_fixed_vrs",
        "label": "2011-12-05 (IGS08) — OSGF Quad4 Fixed-VRS 24h RTCM Stream",
        "historical_date": "2011-12-05",
        "reference_frame": "IGS08",
        "source_file_name": "e2e01_dec2011_fixed_vrs_generated.rtcm3",
        "expected_sha256": "4184a7f2ea1f19c424da706ad36dbdb890e7445dc8275dea314683c99f2fc3c4",
        "mountpoint": "NLGCP_VRS_EXP",
        "target_station": "OSGF",
        "reference_stations": ["ABUZ", "BKFP", "CGGT", "UNEC"],
        "anchor_station": "CGGT",
        "archive_dataset_id": "NLGCP-DATA-2011-001",
        "scientific_notice": (
            "Pre-generated authentic 2011-12-05 IGS08 research RTCM stream "
            "(2,641 frames). Research replay only; not live CORS."
        ),
        "synthetic_data": False,
    },
    {
        "dataset_id": "2024-01-26_igs20_exp_vrs",
        "label": "2024-01-26 (IGS20) — PHRI00NGA Experimental VRS RTCM Stream",
        "historical_date": "2024-01-26",
        "reference_frame": "IGS20",
        "source_file_name": "vrs_2024_01_26_phri_exp.rtcm3",
        "expected_sha256": "d9eb20c31b3e740c5d5abd77e7c500cdb0050b709d23232ec556ed78b90cfba1",
        "mountpoint": "NLGCP_VRS_EXP",
        "target_station": "PHRI00NGA",
        "reference_stations": ["ABFC00NGA", "EKAK00NGA", "MGBO00NGA"],
        "anchor_station": "EKAK00NGA",
        "archive_dataset_id": "NLGCP-DATA-2026-001",
        "scientific_notice": (
            "Pre-generated authentic 2024-01-26 IGS20 research RTCM stream "
            "(31 frames). Research replay only; not live CORS."
        ),
        "synthetic_data": False,
    },
)

_ASSET_UNAVAILABLE_DETAIL = "Required API reference assets are unavailable"


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass
class ControlPlaneState:
    """In-process read-only view of attached local services (optional)."""

    attached_caster: Any | None = None
    event_bus: Any | None = None
    replay_orchestrator: Any | None = None
    processing_manager: Any | None = None
    network_engine: Any | None = None
    phase14e_validation_summary: dict[str, Any] | None = None
    database_status: str = "UNKNOWN"
    nats_status: str = "UNKNOWN"
    ingestor_status: str = "UNKNOWN"
    rtcm_generation_counters: dict[str, int] = field(
        default_factory=lambda: {
            "requests_total": 0,
            "frames_encoded_total": 0,
            "admission_blocked_total": 0,
        }
    )
    # WS3 supervised-runtime state (owned by nlgcp_api.runtime).
    runtime_status: dict[str, Any] = field(
        default_factory=lambda: {
            "state": "NOT_ATTACHED",
            "reason": "runtime attachment has not run",
            "caster": "NOT_ATTACHED",
            "replay": "NOT_ATTACHED",
            "processing": "NOT_ATTACHED",
            "control_enabled": False,
        }
    )


control_plane_state = ControlPlaneState()
v1_router = APIRouter(prefix="/api/v1", tags=["v1-control-plane"])


def _load_verified_station_catalogue() -> list[dict[str, Any]]:
    """Load station coordinate provenance honestly from verified 2011 B-04 & 2024 IGS20 CSVs."""
    stations_by_id: dict[str, dict[str, Any]] = {}
    for asset_path in (B04_STATION_CATALOGUE, IGS20_STATION_CATALOGUE):
        catalogue_path = require_asset(asset_path)
        with catalogue_path.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                sid = (row.get("station_id") or "").strip().upper()
                if not sid:
                    continue
                entry = stations_by_id.setdefault(
                    sid,
                    {
                        "station_id": sid,
                        "live_stream_connected": False,
                        "scientific_validity": "HISTORICAL_ARCHIVE_COORDINATE_PROVENANCE_ONLY",
                        "epochs": [],
                    },
                )
                entry["epochs"].append(
                    {
                        "epoch_window": row.get("window"),
                        "reference_frame": row.get("native_frame"),
                        "coordinate_epoch": row.get("coordinate_epoch") or row.get("epoch_year"),
                        "verification_status": row.get("classification"),
                        "truth_ready": str(row.get("truth_ready", "")).lower() == "true",
                        "ecef_x_m": row.get("x_m"),
                        "ecef_y_m": row.get("y_m"),
                        "ecef_z_m": row.get("z_m"),
                        "antenna_type": row.get("antenna_type"),
                        "receiver_type": row.get("receiver_type"),
                    }
                )
    return [stations_by_id[k] for k in sorted(stations_by_id)]


def _open_security_finding_counts() -> dict[str, int]:
    security_path = require_asset(SECURITY_FINDINGS_REGISTER)
    try:
        data = json.loads(security_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise AssetUnavailableError("security findings register is unreadable") from exc
    if not isinstance(data, dict):
        raise AssetUnavailableError("security findings register is not an object")
    findings = data.get("security_findings")
    if findings is None:
        findings = data.get("findings")
    if not isinstance(findings, list):
        raise AssetUnavailableError("security findings register has no findings list")
    return {
        "total": len(findings),
        "open": sum(
            1
            for finding in findings
            if isinstance(finding, dict) and finding.get("status") == "OPEN"
        ),
    }


@v1_router.get("/health/summary")
def health_summary() -> dict[str, Any]:
    """1. Aggregated process health separated strictly from scientific validity."""
    caster = control_plane_state.attached_caster
    caster_status = (
        caster.status_snapshot().get("caster_status", "STOPPED") if caster else "NOT_ATTACHED"
    )
    return {
        "timestamp_utc": _utc_now_iso(),
        "service": settings.service_name,
        "process_health": "OK",
        "control_plane_separated_from_correction_plane": True,
        "caster_status": caster_status,
        "database_status": control_plane_state.database_status,
        "nats_status": control_plane_state.nats_status,
        "ingestor_status": control_plane_state.ingestor_status,
        "event_bus_stats": (
            control_plane_state.event_bus.stats() if control_plane_state.event_bus else None
        ),
        "scientific_validity": "NOT_ASSESSED",
        "operational_approved": False,
    }


@v1_router.get("/stations/health")
def stations_health() -> dict[str, Any]:
    """Per-station health classification derived from the provenance catalogue.

    The catalogue contains historical verified coordinate epochs only; there
    is no live feed, so every station is honestly classified offline with
    last-seen unavailable. Nothing here asserts reachability.
    """
    try:
        catalogue = _load_verified_station_catalogue()
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    stations = []
    for row in catalogue:
        epochs = row.get("epochs") or []
        stations.append(
            {
                "station_id": row["station_id"],
                "classification": "HISTORICAL_ARCHIVE_OFFLINE",
                "health": "UNAVAILABLE_NO_LIVE_FEED",
                "live_stream_connected": False,
                "last_seen_utc": None,
                "data_freshness": "UNAVAILABLE",
                "constellation_availability": "UNKNOWN_FROM_CATALOGUE",
                "epoch_count": len(epochs),
                "reference_frames": sorted(
                    {str(e.get("reference_frame")) for e in epochs if e.get("reference_frame")}
                ),
                "truth_ready_any": any(bool(e.get("truth_ready")) for e in epochs),
                "scientific_validity": row.get("scientific_validity"),
            }
        )
    return {
        "timestamp_utc": _utc_now_iso(),
        "count": len(stations),
        "live_cors_ingestion_status": "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        "stations": stations,
        "operational_approved": False,
    }


@v1_router.get("/stations")
def list_stations() -> dict[str, Any]:
    """2a. Read-only station provenance catalogue (never fabricates live CORS feeds)."""
    try:
        stations = _load_verified_station_catalogue()
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    return {
        "count": len(stations),
        "live_cors_ingestion_status": "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        "stations": stations,
    }


@v1_router.get("/stations/{station_id}")
def get_station(station_id: str) -> dict[str, Any]:
    """2b. Detailed provenance record for one catalogued station."""
    target = station_id.strip().upper()
    try:
        catalogue = _load_verified_station_catalogue()
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    for row in catalogue:
        if row["station_id"] == target:
            return row
    raise HTTPException(
        status_code=404,
        detail=f"Station {target!r} not found in provenance catalogue",
    )


@v1_router.get("/correction/engine/status")
def correction_engine_status() -> dict[str, Any]:
    """3. Current Phase 6/7/8/11 correction engine policy and gate states."""
    return {
        "timestamp_utc": _utc_now_iso(),
        "decision_policy_version": "v1.0",
        "phase6_operational_spatial_default": "ZERO",
        "phase6_experimental_interior_candidate": "ipp_idw2_causal_and_offline_research_only",
        "phase7_operational_vrs_mode": "VRS_GEOMETRY_ONLY",
        "operational_vrs_permitted": False,
        "operational_approved": False,
        "operational_classification_policy": "FORBIDDEN",
        "active_blockers": [
            "VRS_OPERATIONAL_NOT_APPROVED",
            "AUTHENTIC_LIVE_CORS_STREAM_UNAVAILABLE",
            "HARDWARE_RECEIVER_VALIDATION_BLOCKED",
        ],
    }


@v1_router.get("/correction/rtcm/stats")
def correction_rtcm_stats() -> dict[str, Any]:
    """4. Phase 11 message-family registry statuses and runtime generation counts."""
    registry = MessageFamilyRegistry()
    return {
        "timestamp_utc": _utc_now_iso(),
        "operational_approved": False,
        "counters": dict(control_plane_state.rtcm_generation_counters),
        "message_families": registry.as_dict(),
    }


@v1_router.get("/caster/status")
def caster_status() -> dict[str, Any]:
    """5. Read-only loopback NTRIP caster status snapshot."""
    caster = control_plane_state.attached_caster
    if caster is None:
        return {
            "attached": False,
            "caster_status": "NOT_RUNNING",
            "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
            "operational_approved": False,
        }
    snap = caster.status_snapshot()
    return {
        "attached": True,
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "operational_approved": False,
        **snap,
    }


@v1_router.get("/caster/clients")
def caster_clients() -> dict[str, Any]:
    """6. Secret-free active client session listing (never exposes credentials)."""
    caster = control_plane_state.attached_caster
    sessions = caster.diagnostics.active_sessions_snapshot() if caster is not None else []
    return {
        "active_count": len(sessions),
        "sessions": sessions,
    }


@v1_router.get("/caster/mountpoints")
def caster_mountpoints() -> dict[str, Any]:
    """7. Registered mountpoint metadata including synthetic-only labels."""
    caster = control_plane_state.attached_caster
    if caster is None:
        return {"attached": False, "mountpoints": []}
    rows = []
    for name in caster.registry.names():
        defn = caster.registry.get(name)
        if defn is not None:
            rows.append(
                {
                    "name": defn.name,
                    "identifier": defn.identifier,
                    "format": getattr(defn, "format_name", "UNKNOWN"),
                    "format_details": getattr(defn, "format_details", "UNKNOWN"),
                    "nav_system": defn.nav_system,
                    "synthetic_only": defn.synthetic_only,
                    "experimental_vrs_only": defn.experimental_vrs_only,
                    "operational_approved": False,
                }
            )
    return {"attached": True, "mountpoints": rows}


@v1_router.get("/diagnostics")
def diagnostics_summary() -> dict[str, Any]:
    """8. Separated five-dimension diagnostics without collapsing scientific state."""
    caster = control_plane_state.attached_caster
    if caster is not None:
        caster_health = caster.status_snapshot().get("health", {})
    else:
        caster_health = {
            "SERVICE_HEALTH": "STOPPED",
            "CONNECTION_HEALTH": "IDLE",
            "STREAM_HEALTH": "IDLE",
            "RTCM_FRAME_HEALTH": "NO_FRAMES",
            "SCIENTIFIC_READINESS": "NOT_VALID_SYNTHETIC_TEST_ONLY",
        }
    try:
        security_counts = _open_security_finding_counts()
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    return {
        "timestamp_utc": _utc_now_iso(),
        "control_plane_health": "HEALTHY",
        "caster_health": caster_health,
        "security_findings_summary": security_counts,
    }


@v1_router.get("/diagnostics/errors")
def diagnostics_errors(limit: int = Query(default=50, ge=1, le=200)) -> dict[str, Any]:
    """9. Redacted recent fault events from bounded caster diagnostics ring buffer."""
    bounded_limit = limit
    caster = control_plane_state.attached_caster
    faults = (
        caster.diagnostics.recent_faults_snapshot(limit=bounded_limit) if caster is not None else []
    )
    return {
        "count": len(faults),
        "limit": bounded_limit,
        "events": faults,
    }


@v1_router.get("/readiness/scientific")
def scientific_readiness() -> dict[str, Any]:
    """10. Structured scientific and operational gate ledger (fail-closed)."""
    try:
        security_counts = _open_security_finding_counts()
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    return {
        "timestamp_utc": _utc_now_iso(),
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "gates": {
            "phase6_operational_spatial_model": "ZERO",
            "phase7_operational_vrs_mode": "VRS_GEOMETRY_ONLY",
            "phase8_automatic_vrs": "BLOCKED",
            "phase10_live_cors_ingestion": "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
            "phase11_rtcm_registry_max_status": "SYNTHETICALLY_VALIDATED",
            "phase12_network_boundary": "127.0.0.1_LOOPBACK_ONLY",
            "phase16_field_receiver_validation": "BLOCKED_HARDWARE_ACCESS",
            "b04_2011_coordinates": "VERIFIED_IGS05_IGS08_PPP_FLOAT",
            "b05_causal_atmosphere": "INDEPENDENTLY_VALIDATED_RESEARCH_ONLY",
            "fixed_vrs_synthesis": "AUTHENTIC_DATA_VALIDATED_RESEARCH_ONLY_NOT_OPERATIONAL",
        },
        "security_findings": security_counts,
        "notice": (
            "Control-plane availability does NOT imply scientific positioning validity "
            "or operational RTK/NRTK service approval."
        ),
    }


@v1_router.get("/replay/status")
def replay_status() -> dict[str, Any]:
    """11. Read-only historical RTCM replay orchestrator status (never live CORS)."""
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is not None:
        return dict(orchestrator.status_snapshot())

    caster = control_plane_state.attached_caster
    if caster is not None:
        raw_snap = caster.status_snapshot()
        caster_snap = {
            "attached": True,
            "caster_status": raw_snap.get("caster_status", "STOPPED"),
            "active_clients": raw_snap.get("active_clients", 0),
            "rtcm_frames_received": raw_snap.get("rtcm_frames_received", 0),
            "rtcm_frames_transmitted": raw_snap.get("rtcm_frames_transmitted", 0),
            "crc_failures": raw_snap.get("crc_failures", 0),
            "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        }
    else:
        caster_snap = {
            "attached": False,
            "caster_status": "NOT_ATTACHED",
            "active_clients": 0,
            "rtcm_frames_received": 0,
            "rtcm_frames_transmitted": 0,
            "crc_failures": 0,
            "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        }

    bus = control_plane_state.event_bus
    bus_published = int(bus.stats().get("published_total", 0)) if bus is not None else 0

    return {
        "timestamp_utc": _utc_now_iso(),
        "attached": False,
        "session_id": None,
        "replay_state": "IDLE",
        "source_classification": _HISTORICAL_REPLAY_CLASSIFICATION,
        "safety_notice": _HISTORICAL_REPLAY_SAFETY_NOTICE,
        "live_cors": False,
        "operational_approved": False,
        "selected_dataset": None,
        "available_datasets": [dict(d) for d in _FALLBACK_HISTORICAL_DATASETS],
        "started_at_utc": None,
        "completed_or_stopped_at_utc": None,
        "last_frame_published_utc": None,
        "first_historical_timestamp_utc": None,
        "last_historical_timestamp_utc": None,
        "current_historical_timestamp_utc": None,
        "replay_speed": 1.0,
        "loop_enabled": False,
        "progress": {
            "frames_replayed": 0,
            "total_frames": 0,
            "progress_pct": 0.0,
            "bytes_replayed": 0,
        },
        "stations": [],
        "message_type_counts": {},
        "caster": caster_snap,
        "event_bus": {
            "attached": bus is not None,
            "events_published": bus_published,
        },
        "caster_frames_published": 0,
        "errors": [],
        "warnings": [],
    }


@v1_router.get("/processing/status")
def processing_status() -> dict[str, Any]:
    """12. Read-only Phase 14C GNSS processing & correction-generation status."""
    manager = control_plane_state.processing_manager
    if manager is not None:
        return dict(manager.status_snapshot())

    bus = control_plane_state.event_bus
    caster = control_plane_state.attached_caster
    return {
        "timestamp_utc": _utc_now_iso(),
        "attached": False,
        "processing_state": "IDLE",
        "active_run_id": None,
        "pipeline_classification": _GNSS_PROCESSING_CLASSIFICATION,
        "correction_classification": _GENERATED_CORRECTIONS_CLASSIFICATION,
        "safety_notice": _GNSS_PROCESSING_SAFETY_NOTICE,
        "live_cors": False,
        "operational_approved": False,
        "engine": {
            "pipeline_version": "phase14c-gnss-processing-v1.0",
            "rtklib_tag": "v2.4.2-p13",
            "rtklib_commit": "71db0ffa0d9735697c6adfd06fdf766d0e5ce807",
        },
        "available_datasets": [dict(d) for d in _FALLBACK_RAW_GNSS_DATASETS],
        "latest_run": None,
        "recent_runs": [],
        "total_runs_recorded": 0,
        "event_bus": {
            "attached": bus is not None,
            "events_emitted": 0,
        },
        "caster": {
            "attached": caster is not None,
            "frames_published": 0,
        },
        "warnings": [],
        "errors": [],
    }


def _sanitize_phase14e_experiment(exp: dict[str, Any]) -> dict[str, Any]:
    """Project strictly path-free, credential-free Phase 14E validation metrics."""
    rtcm_gen = exp.get("rtcm_generation") or {}
    recon = exp.get("independent_reconstruction_audit") or {}
    mon = exp.get("monitoring") or {}
    stream = exp.get("streaming_realtime_suite")
    pos_rows: list[dict[str, Any]] = []
    for row in exp.get("positioning_matrix") or []:
        d = row.get("direct_rinex") or {}
        r = row.get("rtcm_mediated") or {}
        pos_rows.append(
            {
                "constellations": row.get("constellations"),
                "strategy": row.get("strategy"),
                "mode": row.get("mode"),
                "direct_horiz_rms_m": d.get("horizontal_rms_m"),
                "rtcm_horiz_rms_m": r.get("horizontal_rms_m"),
                "direct_epoch_availability_pct": d.get("epoch_availability_pct"),
                "rtcm_epoch_availability_pct": r.get("epoch_availability_pct"),
                "rtcm_guard_fix_availability_of_expected_pct": (
                    (r.get("guard_validated_fix_metrics") or {}).get(
                        "fix_availability_of_expected_pct"
                    )
                ),
            }
        )
    stream_summary: dict[str, Any] | None = None
    if isinstance(stream, dict):
        s2s = stream.get("str2str_loopback") or {}
        rcv = stream.get("rtkrcv_loopback") or {}
        full = stream.get("full_session") or {}
        stream_summary = {
            "full_session_acceptance_passed": full.get("acceptance_passed"),
            "full_session_completeness_pct": (full.get("continuity") or {}).get(
                "epoch_completeness_pct"
            ),
            "full_session_crc_failures": (full.get("continuity") or {}).get("crc_failures"),
            "str2str_zero_orphans": s2s.get("zero_orphan_processes"),
            "str2str_reconnected": (s2s.get("interruption_and_reconnection") or {}).get(
                "reconnected_after_outage"
            ),
            "rtkrcv_base_ntrip_connected": rcv.get("base_ntrip_connected"),
            "rtkrcv_clean_shutdown_zero_orphans": rcv.get("clean_shutdown_zero_orphans"),
        }
    return {
        "experiment_id": exp.get("experiment_id"),
        "observation_date": exp.get("observation_date"),
        "reference_frame": exp.get("reference_frame"),
        "base_station_id": exp.get("base_station_id"),
        "rover_station_id": exp.get("rover_station_id"),
        "baseline_km": exp.get("baseline_km"),
        "constellations_encoded": rtcm_gen.get("constellations_encoded", []),
        "message_counts": rtcm_gen.get("message_counts", {}),
        "spec_decoder_passed": (recon.get("clean_room_spec_decoder") or {}).get("passed"),
        "rover_roti_status": (mon.get("rover_roti") or {}).get("status", "UNAVAILABLE"),
        "rover_roti_p95_tecu_per_min": (mon.get("rover_roti") or {}).get("p95_tecu_per_min"),
        "rover_dop_gps_pdop_mean": (
            ((mon.get("rover_dop") or {}).get("gps_only") or {}).get("pdop") or {}
        ).get("mean"),
        "rover_dop_mgnss_pdop_mean": (
            ((mon.get("rover_dop") or {}).get("gps_plus_galileo") or {}).get("pdop") or {}
        ).get("mean"),
        "positioning_summary": pos_rows,
        "streaming_summary": stream_summary,
    }


@v1_router.get("/validation/phase14e/status")
def phase14e_validation_status() -> dict[str, Any]:
    """13. Read-only Phase 14E multi-GNSS & real-time NTRIP validation summary."""
    raw = control_plane_state.phase14e_validation_summary
    base_envelope: dict[str, Any] = {
        "timestamp_utc": _utc_now_iso(),
        "stream_source_classification": "CONTROLLED_HISTORICAL_REPLAY_NOT_LIVE_CORS",
        "safety_notice": (
            "CONTROLLED HISTORICAL MULTI-GNSS REPLAY — RESEARCH VALIDATION ONLY (NOT LIVE CORS)"
        ),
        "live_cors": False,
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "network_boundary": "127.0.0.1_LOOPBACK_ONLY",
        "physical_receiver_validation": "BLOCKED_HARDWARE_ACCESS",
    }
    if not isinstance(raw, dict):
        return {
            **base_envelope,
            "attached": False,
            "status": "UNAVAILABLE",
            "run_id": None,
            "constellations_active": [],
            "roti_status": "UNAVAILABLE",
            "dop_status": "UNAVAILABLE",
            "experiments": {},
        }
    exps_raw = raw.get("experiments") or {}
    exps_sanitized = {
        eid: _sanitize_phase14e_experiment(edata)
        for eid, edata in exps_raw.items()
        if isinstance(edata, dict)
    }
    constellations = sorted(
        {c for ed in exps_sanitized.values() for c in ed.get("constellations_encoded", [])}
    )
    has_roti = any(ed.get("rover_roti_status") == "AVAILABLE" for ed in exps_sanitized.values())
    has_dop = any(ed.get("rover_dop_gps_pdop_mean") is not None for ed in exps_sanitized.values())
    return {
        **base_envelope,
        "attached": True,
        "status": "COMPLETED",
        "run_id": raw.get("run_id"),
        "completed_utc": raw.get("completed_utc"),
        "constellations_active": constellations,
        "roti_status": "AVAILABLE" if has_roti else "UNAVAILABLE",
        "dop_status": "AVAILABLE" if has_dop else "UNAVAILABLE",
        "experiments": exps_sanitized,
    }


# ---------------------------------------------------------------------------
# 2026 Master Engineering Programme additions (read-only, fail-closed)
# ---------------------------------------------------------------------------


def _load_json_catalogue(directory: str) -> list[dict[str, Any]]:
    """Load packaged archive JSON records, failing closed when absent."""
    try:
        paths = list_asset_jsons(directory)
    except AssetUnavailableError as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    records: list[dict[str, Any]] = []
    for path in paths:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError) as exc:
            raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
        if isinstance(data, dict):
            records.append(data)
    return records


@v1_router.get("/infrastructure/status")
def infrastructure_status_endpoint() -> dict[str, Any]:
    """14. Live read-only probes of PostgreSQL / NATS / Redis / Go ingestor."""
    return {"timestamp_utc": _utc_now_iso(), **infrastructure_status()}


_ARCHITECTURE_COMPONENTS: tuple[dict[str, Any], ...] = (
    {
        "id": "gnss_constellation",
        "name": "GNSS Satellites",
        "technology": "GPS / GLONASS / Galileo signals",
        "maturity": "EXTERNAL",
        "validation": "NOT_APPLICABLE",
        "dependencies": [],
        "interface": "L-band signals received by station receivers",
    },
    {
        "id": "reference_stations",
        "name": "Reference Stations (NIGNET archive)",
        "technology": "Archived RINEX 2.11 / 3.04 station observations",
        "maturity": "ARCHIVE_ONLY",
        "validation": "COORDINATES_VERIFIED_PPP_AR",
        "dependencies": ["gnss_constellation"],
        "interface": "RINEX observation files (external data root, immutable)",
    },
    {
        "id": "go_ingestor",
        "name": "GNSS Ingestor (Go)",
        "technology": "Go HTTP health boundary + NTRIP client packages",
        "maturity": "PARTIALLY_INTEGRATED",
        "validation": "UNIT_TESTED_HEALTH_ONLY",
        "dependencies": ["reference_stations"],
        "interface": (
            "HTTP /health /live /ready /status on 127.0.0.1:8081; "
            "NTRIP client library not yet driven by a live loop"
        ),
    },
    {
        "id": "python_ingestion",
        "name": "Recorded/Loopback RTCM Ingestion (Python)",
        "technology": "B-09 Stage A recorded-stream ingestion",
        "maturity": "INTEGRATED_LOOPBACK",
        "validation": "TESTED_LOOPBACK",
        "dependencies": ["reference_stations"],
        "interface": (
            "BoundedEventBus nlgcp.events.v1 (in-process); "
            "external live access BLOCKED_EXTERNAL_ACCESS"
        ),
    },
    {
        "id": "gnss_qc",
        "name": "Observation Quality Control",
        "technology": "research/gnss_qc (Phase 4 profiles)",
        "maturity": "IMPLEMENTED_RESEARCH",
        "validation": "VALIDATED_ON_ARCHIVE",
        "dependencies": ["reference_stations"],
        "interface": "Library pipeline (ACCEPT/WARN profile results)",
    },
    {
        "id": "gnss_processing",
        "name": "GNSS Processing Engine (RTKLIB)",
        "technology": "RTKLIB v2.4.2-p13 rnx2rtkp/convbin via correction-service",
        "maturity": "INTEGRATED_RESEARCH",
        "validation": "VALIDATED_PHASE14C_E",
        "dependencies": ["gnss_qc"],
        "interface": "GnssProcessingManager; GET /api/v1/processing/status (read-only)",
    },
    {
        "id": "pride",
        "name": "PRIDE PPP-AR (offline truth)",
        "technology": "PRIDE PPP-AR 3.2.8 external processor",
        "maturity": "EXTERNAL_VALIDATED",
        "validation": "INDEPENDENT_TRUTH_B04",
        "dependencies": [],
        "interface": "Offline coordinate verification products; not a runtime service",
    },
    {
        "id": "atmospheric",
        "name": "Atmospheric / Spatial Modelling",
        "technology": "research/atmospheric_spatial_model + causal B-05 filters",
        "maturity": "IMPLEMENTED_RESEARCH",
        "validation": "VALIDATED_RESEARCH_ONLY_BEST_ZERO",
        "dependencies": ["gnss_processing"],
        "interface": "Library; operational spatial default ZERO",
    },
    {
        "id": "network_rtk",
        "name": "Network RTK / Network IAR",
        "technology": "research/network_rtk + 2-ZWD network IAR (research)",
        "maturity": "PARTIALLY_IMPLEMENTED_RESEARCH",
        "validation": "PILOT_VALIDATED_NOT_OPERATIONAL",
        "dependencies": ["atmospheric"],
        "interface": "Library; services/nrtk-engine C++ binary is a Phase 1 health shell only",
    },
    {
        "id": "vrs",
        "name": "VRS Generation (experimental)",
        "technology": "research/vrs_generator incl. integer-preserving fixed-VRS",
        "maturity": "EXPERIMENTAL",
        "validation": "AUTHENTIC_DATA_VALIDATED_GEOMETRY_ONLY",
        "dependencies": ["network_rtk"],
        "interface": "Experimental RTCM via correction-service; operational mode VRS_GEOMETRY_ONLY",
    },
    {
        "id": "hybrid_decision",
        "name": "Hybrid Correction Decision",
        "technology": "research/hybrid_decision_engine (Phase 8)",
        "maturity": "IMPLEMENTED_RESEARCH",
        "validation": "VALIDATED_FAIL_CLOSED",
        "dependencies": ["atmospheric", "vrs"],
        "interface": "Library decision records (mode/status/reason_code)",
    },
    {
        "id": "rtcm_generation",
        "name": "RTCM 3.2 Generation",
        "technology": "research/rtcm_generation encoders (1005/1006/1020/1074/1084/1094)",
        "maturity": "IMPLEMENTED",
        "validation": "SYNTHETICALLY_VALIDATED_AND_ARCHIVE_DECODED",
        "dependencies": ["hybrid_decision"],
        "interface": "Encoder library + MessageFamilyRegistry; GET /api/v1/correction/rtcm/stats",
    },
    {
        "id": "rtcm_replay",
        "name": "Historical RTCM Replay",
        "technology": "correction-service HistoricalReplayOrchestrator",
        "maturity": "INTEGRATED_LOOPBACK",
        "validation": "TESTED_LOOPBACK",
        "dependencies": ["rtcm_generation"],
        "interface": "GET /api/v1/replay/status (read-only); loopback caster mountpoints",
    },
    {
        "id": "ntrip_caster",
        "name": "NTRIP Caster (loopback only)",
        "technology": "correction-service LocalNtripCaster",
        "maturity": "INTEGRATED_LOOPBACK",
        "validation": "TESTED_LOOPBACK_BYTE_EXACT",
        "dependencies": ["rtcm_replay"],
        "interface": "127.0.0.1 TCP NTRIP v1/v2; GET /api/v1/caster/* (read-only)",
    },
    {
        "id": "software_rover",
        "name": "Software Rover (RTKLIB)",
        "technology": "RTKLIB rnx2rtkp + rtkrcv/str2str loopback",
        "maturity": "VALIDATED_ARCHIVED_DATA",
        "validation": "PHASE14D_E_56_RUNS_0_ESCAPES",
        "dependencies": ["ntrip_caster"],
        "interface": "Offline .pos solutions audited against PRIDE truth",
    },
    {
        "id": "postgres",
        "name": "PostgreSQL / PostGIS",
        "technology": "Alembic migrations (4 revisions, 16 tables)",
        "maturity": "SCHEMA_IMPLEMENTED_RUNTIME_OPTIONAL",
        "validation": "MIGRATIONS_TESTED",
        "dependencies": [],
        "interface": (
            "Station-metadata repository (psycopg) + /api/v1/infrastructure/status probe; "
            "API catalogue is asset-backed by default"
        ),
    },
    {
        "id": "nats",
        "name": "NATS JetStream",
        "technology": "Compose nats:2.11 + nlgcp.events.v1 contracts",
        "maturity": "PARTIALLY_INTEGRATED",
        "validation": "CONTRACTS_AND_PROBE",
        "dependencies": [],
        "interface": (
            "In-process BoundedEventBus by default; "
            "wire INFO probe via /api/v1/infrastructure/status"
        ),
    },
    {
        "id": "redis",
        "name": "Redis",
        "technology": "Compose redis:8-alpine",
        "maturity": "NOT_INTEGRATED",
        "validation": "NONE",
        "dependencies": [],
        "interface": "Container + PING probe only; no application client wiring",
    },
    {
        "id": "api",
        "name": "Control-Plane API (FastAPI)",
        "technology": "FastAPI read-only /api/v1",
        "maturity": "INTEGRATED_READ_ONLY",
        "validation": "TESTED_44_API_TESTS",
        "dependencies": ["postgres", "nats", "redis", "go_ingestor"],
        "interface": "HTTP JSON, loopback CORS; operational_approved=false on every payload",
    },
    {
        "id": "mission_control",
        "name": "Mission Control (Next.js)",
        "technology": "Next.js Operations Centre",
        "maturity": "INTEGRATED_READ_ONLY",
        "validation": "TESTED_VITEST",
        "dependencies": ["api"],
        "interface": "Browser fetch to API base URL (127.0.0.1:8000 loopback fallback)",
    },
)


@v1_router.get("/architecture")
def architecture() -> dict[str, Any]:
    """15. Actual (not aspirational) component inventory and data flows."""
    return {
        "timestamp_utc": _utc_now_iso(),
        "components": [dict(c) for c in _ARCHITECTURE_COMPONENTS],
        "flows": [
            {
                "from": "gnss_constellation",
                "to": "reference_stations",
                "label": "signals -> station receivers",
            },
            {
                "from": "reference_stations",
                "to": "go_ingestor",
                "label": "configured CORS streams (disabled: BLOCKED_EXTERNAL_ACCESS)",
            },
            {
                "from": "reference_stations",
                "to": "python_ingestion",
                "label": "recorded RTCM -> events (Stage A)",
            },
            {"from": "reference_stations", "to": "gnss_qc", "label": "RINEX observations"},
            {"from": "gnss_qc", "to": "gnss_processing", "label": "QC-accepted sessions"},
            {
                "from": "gnss_processing",
                "to": "atmospheric",
                "label": "geometry / STEC / ZWD estimates",
            },
            {
                "from": "atmospheric",
                "to": "network_rtk",
                "label": "spatial corrections (operational default ZERO)",
            },
            {"from": "network_rtk", "to": "vrs", "label": "network solution (experimental)"},
            {"from": "vrs", "to": "hybrid_decision", "label": "candidate correction modes"},
            {
                "from": "hybrid_decision",
                "to": "rtcm_generation",
                "label": "approved research corrections only",
            },
            {"from": "rtcm_generation", "to": "rtcm_replay", "label": "RTCM streams"},
            {"from": "rtcm_replay", "to": "ntrip_caster", "label": "loopback NTRIP mountpoints"},
            {
                "from": "ntrip_caster",
                "to": "software_rover",
                "label": "correction consumption (loopback)",
            },
            {"from": "pride", "to": "software_rover", "label": "independent truth coordinates"},
            {"from": "api", "to": "mission_control", "label": "read-only JSON telemetry"},
        ],
        "operational_approved": False,
        "note": (
            "Maturity labels describe the repository as audited in 2026; "
            "planned/future components are not listed as implemented."
        ),
    }


@v1_router.get("/experiments")
def list_experiments() -> dict[str, Any]:
    """16. Research-archive experiment catalogue (B-00 provenance records)."""
    records = _load_json_catalogue(EXPERIMENTS_DIR)
    experiments = [
        {
            "experiment_id": r.get("experiment_id"),
            "title": r.get("title"),
            "milestone": r.get("milestone"),
            "status": r.get("status"),
            "data_classification": r.get("data_classification"),
            "datasets": r.get("datasets") or [],
            "validation_highest_level": (r.get("validation") or {}).get("highest_level"),
            "reproducibility_status": (r.get("reproducibility") or {}).get("status"),
            "summary_results": (r.get("summary_results") or "")[:400] or None,
        }
        for r in records
    ]
    experiments.sort(key=lambda e: str(e.get("experiment_id")))
    return {
        "timestamp_utc": _utc_now_iso(),
        "count": len(experiments),
        "experiments": experiments,
        "operational_approved": False,
    }


@v1_router.get("/datasets")
def list_datasets() -> dict[str, Any]:
    """17. Research-archive dataset catalogue (B-00 provenance records)."""
    records = _load_json_catalogue(DATASETS_DIR)
    datasets = [
        {
            "dataset_id": r.get("dataset_id"),
            "name": r.get("name"),
            "dataset_type": r.get("dataset_type"),
            "source_classification": r.get("source_classification"),
            "source_provider": r.get("source_provider"),
            "immutable_source": r.get("immutable_source"),
            "integrity_sha256": (r.get("integrity") or {}).get("sha256"),
            "availability": (r.get("registration") or {}).get("availability")
            or (r.get("integrity") or {}).get("status"),
        }
        for r in records
    ]
    datasets.sort(key=lambda d: str(d.get("dataset_id")))
    return {
        "timestamp_utc": _utc_now_iso(),
        "count": len(datasets),
        "datasets": datasets,
        "operational_approved": False,
    }


@v1_router.get("/replay/datasets")
def replay_datasets() -> dict[str, Any]:
    """18. Replayable historical RTCM datasets (never live CORS)."""
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is not None:
        snap = dict(orchestrator.status_snapshot())
        return {
            "timestamp_utc": _utc_now_iso(),
            "attached": True,
            "datasets": snap.get("available_datasets") or [],
            "safety_notice": _HISTORICAL_REPLAY_SAFETY_NOTICE,
            "operational_approved": False,
        }
    return {
        "timestamp_utc": _utc_now_iso(),
        "attached": False,
        "datasets": [dict(d) for d in _FALLBACK_HISTORICAL_DATASETS],
        "safety_notice": _HISTORICAL_REPLAY_SAFETY_NOTICE,
        "operational_approved": False,
    }


@v1_router.get("/processing/datasets")
def processing_datasets() -> dict[str, Any]:
    """19. Raw historical GNSS datasets usable by the processing manager."""
    manager = control_plane_state.processing_manager
    if manager is not None:
        snap = dict(manager.status_snapshot())
        return {
            "timestamp_utc": _utc_now_iso(),
            "attached": True,
            "datasets": snap.get("available_datasets") or [],
            "safety_notice": _GNSS_PROCESSING_SAFETY_NOTICE,
            "operational_approved": False,
        }
    return {
        "timestamp_utc": _utc_now_iso(),
        "attached": False,
        "datasets": [dict(d) for d in _FALLBACK_RAW_GNSS_DATASETS],
        "safety_notice": _GNSS_PROCESSING_SAFETY_NOTICE,
        "operational_approved": False,
    }


@v1_router.get("/validation/rover/status")
def rover_validation_status() -> dict[str, Any]:
    """20. Software-rover evidence ledger (archived runs; no live rover)."""
    return {
        "timestamp_utc": _utc_now_iso(),
        "software_rover": {
            "status": "VALIDATED_ON_ARCHIVED_DATA",
            "engine": "RTKLIB v2.4.2-p13 rnx2rtkp (pinned), plus str2str/rtkrcv loopback",
            "evidence_run": "phase14e-20261204T054439Z-ad9d64",
            "full_day_runs": 56,
            "guard_accepted_fix_epochs": 24750,
            "false_fix_escapes": 0,
            "phase14d_regression_parity_h_mm": {"static": 2.52, "kinematic": 5.31},
            "classification": "RESEARCH_VALIDATION_ONLY",
        },
        "physical_rover": {
            "status": "BLOCKED_HARDWARE_ACCESS",
            "validation": "NOT_PERFORMED",
        },
        "live_cors": False,
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "notice": (
            "Software-rover results on archived Nigerian data are not physical "
            "field validation and carry no operational accuracy claim."
        ),
    }


@v1_router.get("/security/findings")
def security_findings() -> dict[str, Any]:
    """21. Security register as-recorded (MC-07; statuses are never altered here)."""
    try:
        path = require_asset(SECURITY_FINDINGS_REGISTER)
        data = json.loads(path.read_text(encoding="utf-8"))
    except (AssetUnavailableError, OSError, ValueError) as exc:
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL) from exc
    findings_raw = data.get("security_findings") if isinstance(data, dict) else None
    if not isinstance(findings_raw, list):
        raise HTTPException(status_code=503, detail=_ASSET_UNAVAILABLE_DETAIL)
    findings = []
    for f in findings_raw:
        if not isinstance(f, dict):
            continue
        findings.append(
            {
                "security_id": f.get("security_id"),
                "severity": f.get("severity"),
                "area": f.get("area"),
                "status": f.get("status"),
                "summary": f.get("summary"),
                "blocks_non_loopback_deployment": f.get("blocks_non_loopback_deployment"),
                "current_lab_mitigation": f.get("current_lab_mitigation"),
            }
        )
    return {
        "timestamp_utc": _utc_now_iso(),
        "audit_date": data.get("audit_date") if isinstance(data, dict) else None,
        "count": len(findings),
        "open_count": sum(1 for f in findings if f.get("status") == "OPEN"),
        "findings": findings,
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "note": (
            "Register reproduced as recorded; Mission Control never closes or downgrades a finding."
        ),
    }


# --- WS3 supervised runtime + gated control (lab only) ---------------------

_audit_logger = logging.getLogger("nlgcp_api.audit")


def _audit_control(action: str, *, dataset_id: str | None = None) -> None:
    """Structured audit record for an accepted control action.

    Actor identity is the deployment boundary (server-side proxy/token
    holder); the record carries action + dataset only, never credentials,
    headers, or filesystem paths.
    """
    _audit_logger.info(
        "control_action %s",
        json.dumps(
            {
                "event": "control_action",
                "action": action,
                "dataset_id": dataset_id,
                "timestamp_utc": _utc_now_iso(),
            },
            sort_keys=True,
        ),
    )


def _processing_output_root() -> Path:
    """Fixed server-side output root for API-initiated runs.

    Client-supplied ``output_dir`` values are ignored: supervisor runs always
    land under ``<data_root>/processed/api-runs`` (outside immutable raw
    areas, inside the read-write ``processed`` bind mount).
    """
    root = resolve_data_root(settings) / "processed" / "api-runs"
    root.mkdir(parents=True, exist_ok=True)
    return root


_RUN_FILE_ALLOWLIST = ("processing_manifest.json", "solution.pos", "generated.rtcm3")


def _run_file_path(run_id: str, filename: str) -> Path:
    """Resolve one downloadable run artefact, or raise 404.

    ``run_id`` must match the manager-generated shape and ``filename`` must
    be on the fixed allowlist; the resolved path must stay inside the
    server-side output root (no traversal, no arbitrary file reads).
    """
    import re

    if not re.fullmatch(r"proc-\d{8}T\d{6}Z-[0-9a-f]{8}", run_id):
        raise HTTPException(status_code=404, detail="RUN_NOT_FOUND")
    if filename not in _RUN_FILE_ALLOWLIST:
        raise HTTPException(status_code=404, detail="RUN_FILE_NOT_AVAILABLE")
    run_dir = (_processing_output_root() / run_id).resolve()
    candidates = {
        "processing_manifest.json": run_dir / "processing_manifest.json",
        "solution.pos": run_dir / "intermediate" / "rtklib" / "solution.pos",
        "generated.rtcm3": run_dir / "corrections" / f"{run_id}.rtcm3",
    }
    target = candidates[filename].resolve()
    if not target.is_relative_to(run_dir) or not target.is_file():
        raise HTTPException(status_code=404, detail="RUN_FILE_NOT_AVAILABLE")
    return target


def _persisted_run_summaries() -> list[dict[str, Any]]:
    """Summaries of completed on-disk runs (survive API restarts)."""
    root = _processing_output_root()
    summaries: list[dict[str, Any]] = []
    for run_dir in sorted(root.glob("proc-*"), reverse=True):
        manifest_path = run_dir / "processing_manifest.json"
        if not manifest_path.is_file():
            continue
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if not isinstance(manifest, dict):
            continue
        baseline = manifest.get("rtklib_baseline") or {}
        files = sorted(
            name
            for name in _RUN_FILE_ALLOWLIST
            if (
                run_dir / "intermediate" / "rtklib" / "solution.pos"
                if name == "solution.pos"
                else run_dir / "corrections" / f"{run_dir.name}.rtcm3"
                if name == "generated.rtcm3"
                else manifest_path
            ).is_file()
        )
        summaries.append(
            {
                "run_id": manifest.get("run_id"),
                "status": manifest.get("status"),
                "dataset_id": manifest.get("dataset_id"),
                "completed_at_utc": manifest.get("completed_at_utc"),
                "duration_s": manifest.get("duration_s"),
                "config_sha256": manifest.get("config_sha256"),
                "rtklib_epochs_solved": baseline.get("epochs_solved") if baseline else None,
                "rtklib_fix_epochs": baseline.get("fix_epochs") if baseline else None,
                "available_files": files,
            }
        )
    return summaries[:50]


def _control_gate_or_403(
    authorization: str | None, supplied_control_token: str | None = None
) -> None:
    from nlgcp_api.runtime import supervisor

    allowed, reason = supervisor.control_gate(authorization, supplied_control_token)
    if allowed:
        return
    status = 403 if reason in ("CONTROL_DISABLED", "CONTROL_TOKEN_NOT_CONFIGURED") else 401
    raise HTTPException(status_code=status, detail=reason)


@v1_router.get("/runtime/status")
def runtime_status() -> dict[str, Any]:
    """22. Supervised runtime attachment state (truthful; never fabricated)."""
    status = dict(control_plane_state.runtime_status)
    # Reflect live attachment even if a test/script attached managers directly.
    if control_plane_state.replay_orchestrator is not None:
        status["replay"] = "ATTACHED"
        status["caster"] = "ATTACHED"
        if status.get("state") == "NOT_ATTACHED":
            status["state"] = "AVAILABLE"
            status["reason"] = "managers attached by host process"
    if control_plane_state.processing_manager is not None:
        status["processing"] = "ATTACHED"
    status.setdefault("control_enabled", False)
    status["operational_approved"] = False
    status["operational_classification"] = "FORBIDDEN"
    return {"timestamp_utc": _utc_now_iso(), **status}


@v1_router.post("/replay/start")
async def replay_start(
    request: Request,
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """23. Start a supervised historical replay (gated; disabled by default)."""
    _control_gate_or_403(authorization, x_nlgcp_control_token)
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is None:
        raise HTTPException(status_code=409, detail="REPLAY_NOT_ATTACHED")
    try:
        body = await request.json()
    except Exception:
        body = {}
    if not isinstance(body, dict):
        body = {}
    dataset_id = body.get("dataset_id") or None
    speed = body.get("speed")
    try:
        snapshot = orchestrator.start(
            dataset_id=str(dataset_id) if dataset_id else None,
            speed=float(speed) if speed is not None else None,
        )
    except Exception as exc:
        raise HTTPException(status_code=409, detail=type(exc).__name__) from exc
    _audit_control("replay_start", dataset_id=str(dataset_id) if dataset_id else None)
    return {"accepted": True, "replay": snapshot, "operational_approved": False}


@v1_router.post("/replay/pause")
def replay_pause(
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """24. Pause the supervised replay (gated)."""
    _control_gate_or_403(authorization, x_nlgcp_control_token)
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is None:
        raise HTTPException(status_code=409, detail="REPLAY_NOT_ATTACHED")
    try:
        snapshot = orchestrator.pause()
    except Exception as exc:
        raise HTTPException(status_code=409, detail=type(exc).__name__) from exc
    _audit_control("replay_pause")
    return {"accepted": True, "replay": snapshot, "operational_approved": False}


@v1_router.post("/replay/resume")
def replay_resume(
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """25. Resume the supervised replay (gated)."""
    _control_gate_or_403(authorization, x_nlgcp_control_token)
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is None:
        raise HTTPException(status_code=409, detail="REPLAY_NOT_ATTACHED")
    try:
        snapshot = orchestrator.resume()
    except Exception as exc:
        raise HTTPException(status_code=409, detail=type(exc).__name__) from exc
    _audit_control("replay_resume")
    return {"accepted": True, "replay": snapshot, "operational_approved": False}


@v1_router.post("/replay/stop")
def replay_stop(
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """26. Stop the supervised replay (gated)."""
    _control_gate_or_403(authorization, x_nlgcp_control_token)
    orchestrator = control_plane_state.replay_orchestrator
    if orchestrator is None:
        raise HTTPException(status_code=409, detail="REPLAY_NOT_ATTACHED")
    try:
        snapshot = orchestrator.stop(timeout_s=5.0)
    except Exception as exc:
        raise HTTPException(status_code=409, detail=type(exc).__name__) from exc
    _audit_control("replay_stop")
    return {"accepted": True, "replay": snapshot, "operational_approved": False}


async def _start_supervised_processing(
    request: Request,
    authorization: str | None,
    supplied_control_token: str | None = None,
    *,
    run_baseline: bool,
    action: str,
) -> dict[str, Any]:
    """Shared gated processing/rover start path.

    The output directory is fixed server-side (client values ignored) and
    the dataset/station choices are validated by the manager's allowlists.
    ``run_baseline=True`` additionally executes the pinned RTKLIB
    single-base diagnostic (software-rover positioning on archived data);
    it requires an explicit secondary (rover) station.
    """
    _control_gate_or_403(authorization, supplied_control_token)
    manager = control_plane_state.processing_manager
    if manager is None:
        raise HTTPException(status_code=409, detail="PROCESSING_NOT_ATTACHED")
    try:
        body = await request.json()
    except Exception:
        raise HTTPException(status_code=400, detail="JSON body required") from None
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="JSON object required")
    secondary = body.get("secondary_station_id")
    if run_baseline and not (isinstance(secondary, str) and secondary.strip()):
        raise HTTPException(
            status_code=400, detail="secondary_station_id required for rover baseline"
        )
    # AUD-17 workload restriction (API layer only; direct library/script
    # use is unaffected): supervised datasets are single-day archives at
    # native 30 s sampling (2,880 epochs/day), so larger requests are
    # operator error. This is a sanity bound, NOT a validated-performance
    # claim — full-day runs under the deployment memory cap remain
    # unvalidated until the Phase 3 benchmark procedure is executed.
    raw_max_epochs = body.get("max_epochs", 60)
    if (
        isinstance(raw_max_epochs, bool)
        or not isinstance(raw_max_epochs, int)
        or not (1 <= raw_max_epochs <= 2880)
    ):
        raise HTTPException(
            status_code=400,
            detail="max_epochs out of supported range (1..2880)",
        )
    from nlgcp_correction_service.gnss_processing import GnssProcessingConfig

    try:
        config = GnssProcessingConfig(
            dataset_id=str(body.get("dataset_id") or ""),
            # Server-fixed output root; any client output_dir is ignored.
            output_dir=str(_processing_output_root()),
            reference_station_id=body.get("reference_station_id"),
            secondary_station_id=secondary,
            max_epochs=raw_max_epochs,
            publish_to_caster=bool(body.get("publish_to_caster", False)),
            run_rtklib_baseline=run_baseline,
        )
        config.validate()
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=400, detail=type(exc).__name__) from exc
    from nlgcp_api.runtime import supervisor

    result = supervisor.start_processing_run(config)
    if not result["accepted"]:
        raise HTTPException(status_code=409, detail=result["reason"])
    _audit_control(action, dataset_id=config.dataset_id)
    return {
        **result,
        "dataset_id": config.dataset_id,
        "run_rtklib_baseline": run_baseline,
        "operational_approved": False,
    }


@v1_router.post("/processing/run")
async def processing_run(
    request: Request,
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """27. Start a supervised processing run on the worker thread (gated)."""
    return await _start_supervised_processing(
        request,
        authorization,
        x_nlgcp_control_token,
        run_baseline=False,
        action="processing_run",
    )


@v1_router.post("/rover/run")
async def rover_run(
    request: Request,
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """27b. Software-rover positioning on archived data (gated).

    Runs the processing pipeline with the pinned RTKLIB single-base
    diagnostic baseline enabled (reference → secondary/rover station).
    Archived-data research positioning only — never physical field
    validation, never an operational accuracy claim.
    """
    return await _start_supervised_processing(
        request,
        authorization,
        x_nlgcp_control_token,
        run_baseline=True,
        action="rover_run",
    )


@v1_router.get("/processing/runs")
def list_processing_runs() -> dict[str, Any]:
    """27c. Persisted run summaries from disk (survive API restarts)."""
    try:
        runs = _persisted_run_summaries()
    except Exception:
        runs = []
    return {
        "timestamp_utc": _utc_now_iso(),
        "runs": runs,
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
    }


@v1_router.get("/processing/runs/{run_id}/files/{filename}")
def download_processing_run_file(run_id: str, filename: str) -> FileResponse:
    """27d. Download one allowlisted artefact of a persisted run."""
    target = _run_file_path(run_id, filename)
    media_types = {
        "processing_manifest.json": "application/json",
        "solution.pos": "text/plain",
        "generated.rtcm3": "application/octet-stream",
    }
    return FileResponse(
        target,
        media_type=media_types[filename],
        filename=f"{run_id}-{filename}",
    )


@v1_router.post("/network/rover/observation")
async def network_rover_observation(
    request: Request,
    authorization: str | None = Header(default=None),
    x_nlgcp_control_token: str | None = Header(default=None, alias="X-NLGCP-Control-Token"),
) -> dict[str, Any]:
    """Sprint S5: authenticated rover intake into the WS5 network engine.

    Gated exactly like the other control POSTs (disabled by default).
    Accepts either an NMEA GGA sentence (``{"session_id", "gga"}``,
    checksum-validated by the engine) or a direct geodetic position
    (``{"session_id", "latitude_deg", "longitude_deg", "height_m"}``).
    Invalid/back-fix input is fail-closed by the engine: the decision
    comes back BLOCKED with reasons, never a stale fallback position.
    """
    import math as _math

    _control_gate_or_403(authorization, x_nlgcp_control_token)
    engine = control_plane_state.network_engine
    if engine is None:
        raise HTTPException(status_code=409, detail="NETWORK_ENGINE_NOT_ATTACHED")
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="INVALID_JSON_BODY") from exc
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="BODY_MUST_BE_OBJECT")
    session_id = body.get("session_id")
    if not isinstance(session_id, str) or not session_id.strip() or len(session_id) > 128:
        raise HTTPException(status_code=400, detail="INVALID_SESSION_ID")
    if "gga" in body:
        gga = body.get("gga")
        if not isinstance(gga, str) or not gga.strip():
            raise HTTPException(status_code=400, detail="INVALID_GGA")
        decision = engine.update_rover_gga(session_id, gga, received_utc=_now())
    else:
        lat_raw, lon_raw, height_raw = (
            body.get("latitude_deg"),
            body.get("longitude_deg"),
            body.get("height_m", 0.0),
        )
        if (
            isinstance(lat_raw, bool)
            or not isinstance(lat_raw, (int, float))
            or isinstance(lon_raw, bool)
            or not isinstance(lon_raw, (int, float))
            or isinstance(height_raw, bool)
            or not isinstance(height_raw, (int, float))
        ):
            raise HTTPException(status_code=400, detail="INVALID_COORDINATES")
        lat_f, lon_f, height_f = float(lat_raw), float(lon_raw), float(height_raw)
        if not (
            _math.isfinite(lat_f)
            and -90.0 <= lat_f <= 90.0
            and _math.isfinite(lon_f)
            and -180.0 <= lon_f <= 180.0
            and _math.isfinite(height_f)
        ):
            raise HTTPException(status_code=400, detail="INVALID_COORDINATES")
        from nlgcp_correction_service.network_engine import RoverPosition

        decision = engine.update_rover(
            session_id,
            RoverPosition(lat_f, lon_f, height_f, "API_DIRECT", _now()),
            now_utc=_now(),
        )
    events = engine.session_events(session_id)
    return {
        **decision.as_dict(),
        "accepted": decision.status != "BLOCKED",
        "events_tail": events[-3:],
    }


@v1_router.get("/network/status")
def network_status() -> dict[str, Any]:
    """28. WS5 rover-aware network engine state (read-only; no rover session yet)."""
    engine = control_plane_state.network_engine
    base: dict[str, Any] = {
        "timestamp_utc": _utc_now_iso(),
        "operational_approved": False,
        "operational_classification": "FORBIDDEN",
        "classification": "RESEARCH_VALIDATION_ONLY",
    }
    if engine is None:
        return {
            **base,
            "attached": False,
            "status": "NOT_ATTACHED",
            "reason": (
                control_plane_state.runtime_status.get("network_reason")
                or "engine not attached"
            ),
        }
    cfg = engine._config  # same process; read-only reporting below
    return {
        **base,
        "attached": True,
        "status": "ATTACHED",
        "mode": cfg.mode,
        "allow_experimental": bool(cfg.allow_experimental),
        "spatial_method": cfg.spatial_method,
        "catalogue_stations": len(engine._stations),
        "observed_stations": len(engine.station_statuses(now_utc=_now())),
    }


def _now() -> Any:
    from datetime import datetime

    return datetime.now(UTC)
