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
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, HTTPException
from nlgcp_rtcm_generation.registry import MessageFamilyRegistry

from nlgcp_api.config import settings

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

_REPO_ROOT = Path(__file__).resolve().parents[4]
_B04_CATALOGUE_CSV = _REPO_ROOT / "docs/research/b04_station_coordinate_catalogue.csv"
_IGS20_2024_CATALOGUE_CSV = _REPO_ROOT / "docs/research/igs20_2024_station_coordinate_catalogue.csv"
_ARCHIVE_SECURITY_JSON = _REPO_ROOT / "research/archive/validation/security_findings_register.json"


def _utc_now_iso() -> str:
    return datetime.now(UTC).isoformat().replace("+00:00", "Z")


@dataclass
class ControlPlaneState:
    """In-process read-only view of attached local services (optional)."""

    attached_caster: Any | None = None
    event_bus: Any | None = None
    replay_orchestrator: Any | None = None
    processing_manager: Any | None = None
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


control_plane_state = ControlPlaneState()
v1_router = APIRouter(prefix="/api/v1", tags=["v1-control-plane"])


def _load_verified_station_catalogue() -> list[dict[str, Any]]:
    """Load station coordinate provenance honestly from verified 2011 B-04 & 2024 IGS20 CSVs."""
    stations_by_id: dict[str, dict[str, Any]] = {}
    for catalogue_path in (_B04_CATALOGUE_CSV, _IGS20_2024_CATALOGUE_CSV):
        if not catalogue_path.is_file():
            continue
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
    if not _ARCHIVE_SECURITY_JSON.is_file():
        return {"open": 0, "total": 0}
    try:
        data = json.loads(_ARCHIVE_SECURITY_JSON.read_text(encoding="utf-8"))
        findings = data.get("security_findings") or data.get("findings", [])
        return {
            "total": len(findings),
            "open": sum(1 for f in findings if f.get("status") == "OPEN"),
        }
    except (OSError, ValueError):
        return {"open": 0, "total": 0}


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


@v1_router.get("/stations")
def list_stations() -> dict[str, Any]:
    """2a. Read-only station provenance catalogue (never fabricates live CORS feeds)."""
    stations = _load_verified_station_catalogue()
    return {
        "count": len(stations),
        "live_cors_ingestion_status": "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        "stations": stations,
    }


@v1_router.get("/stations/{station_id}")
def get_station(station_id: str) -> dict[str, Any]:
    """2b. Detailed provenance record for one catalogued station."""
    target = station_id.strip().upper()
    for row in _load_verified_station_catalogue():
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
    return {
        "timestamp_utc": _utc_now_iso(),
        "control_plane_health": "HEALTHY",
        "caster_health": caster_health,
        "security_findings_summary": _open_security_finding_counts(),
    }


@v1_router.get("/diagnostics/errors")
def diagnostics_errors(limit: int = 50) -> dict[str, Any]:
    """9. Redacted recent fault events from bounded caster diagnostics ring buffer."""
    bounded_limit = max(1, min(limit, 200))
    caster = control_plane_state.attached_caster
    faults = (
        caster.diagnostics.recent_faults_snapshot(limit=bounded_limit)
        if caster is not None
        else []
    )
    return {
        "count": len(faults),
        "limit": bounded_limit,
        "events": faults,
    }


@v1_router.get("/readiness/scientific")
def scientific_readiness() -> dict[str, Any]:
    """10. Structured scientific and operational gate ledger (fail-closed)."""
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
        "security_findings": _open_security_finding_counts(),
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
            "CONTROLLED HISTORICAL MULTI-GNSS REPLAY — RESEARCH VALIDATION ONLY "
            "(NOT LIVE CORS)"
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
        {
            c
            for ed in exps_sanitized.values()
            for c in ed.get("constellations_encoded", [])
        }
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
