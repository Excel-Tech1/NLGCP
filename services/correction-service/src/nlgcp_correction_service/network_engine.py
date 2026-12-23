"""Rover-aware streaming Network RTK engine layer (WS5).

This module is the *service layer* the C++ shell never became: it consumes
synchronised observation epochs (WS4 ``EpochSynchroniser``), accepts rover
positions (directly or via NMEA GGA), selects a reference-station subset,
evaluates network geometry (inside-hull test in a shared ENU frame), and
decides a correction strategy under fail-closed rules:

* operational defaults stay locked (``GEOMETRY_ONLY``;
  ``BEST = ZERO`` is not silently replaced);
* experimental Fixed-VRS requires an explicit opt-in flag and is labelled
  ``EXPERIMENTAL``/``RESEARCH_VALIDATION`` end-to-end (never operational);
* stale epochs, station loss, outside-hull geometry and invalid rover
  fixes all fail closed — no correction is fabricated;
* FKP/MAC remain unsupported (no code path exists or is claimed).

Correction *generation* itself is delegated to the existing research
algorithms through a provider protocol. The default provider
(``ArchivedFixedVrsProvider``) wraps the validated Fixed-VRS batch synthesis
(2011-12-05 quad, `resolve_reference_network_iar` +
`synthesize_fixed_vrs_from_network_field` + `encode_fixed_vrs_to_rtcm`)
for archived windows; it returns the synthesis' own status verbatim.
Scientific performance claims remain exactly those of Phase 14D/E and the
Fixed-VRS sprint — see PHASE_05 report; nothing here extends them.
"""

from __future__ import annotations

import csv
import json
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

from nlgcp_atmospheric_model.interpolation import enu_2d
from nlgcp_single_base.coordinates import (
    EcefCoordinate,
    GeodeticCoordinate,
    ecef_distance_m,
    geodetic_to_ecef,
)

from nlgcp_correction_service.epoch_sync import EpochSynchroniser, StationMonitor

_REPO_ROOT = Path(__file__).resolve().parents[4]

MODE_GEOMETRY_ONLY = "GEOMETRY_ONLY"
MODE_FIXED_VRS_EXPERIMENTAL = "FIXED_VRS_EXPERIMENTAL"
MODE_SINGLE_BASE_CANDIDATE = "SINGLE_BASE_CANDIDATE"


@dataclass(frozen=True)
class RoverPosition:
    latitude_deg: float
    longitude_deg: float
    height_m: float
    source: str
    received_utc: datetime

    def ecef(self) -> tuple[float, float, float]:
        e = geodetic_to_ecef(
            GeodeticCoordinate(self.latitude_deg, self.longitude_deg, self.height_m)
        )
        return (e.x_m, e.y_m, e.z_m)


def _nmea_dm_to_deg(value: str, hemisphere: str) -> float:
    raw = float(value)
    degrees = int(raw // 100)
    minutes = raw - degrees * 100
    result = degrees + minutes / 60.0
    if hemisphere in ("S", "W"):
        result = -result
    return result


def parse_gga(sentence: str, *, received_utc: datetime) -> RoverPosition | None:
    """Parse one NMEA GGA sentence (checksum-validated when present).

    Returns None for malformed/checksum-bad/fix-less sentences — callers
    must fail closed, never fall back to a stale or invented position.
    """
    text = sentence.strip()
    if not text.startswith("$") or "GGA" not in text[:6]:
        return None
    if "*" in text:
        body, _, chk = text.partition("*")
        try:
            expected = int(chk[:2], 16)
        except ValueError:
            return None
        actual = 0
        for ch in body[1:]:
            actual ^= ord(ch)
        if actual != expected:
            return None
        text = body
    parts = text.split(",")
    if len(parts) < 10:
        return None
    try:
        fix_quality = int(parts[6])
        if fix_quality < 1 or not parts[2] or not parts[4]:
            return None
        lat = _nmea_dm_to_deg(parts[2], parts[3])
        lon = _nmea_dm_to_deg(parts[4], parts[5])
        height = float(parts[9]) if parts[9] else 0.0
    except (ValueError, IndexError):
        return None
    if not (-90.0 <= lat <= 90.0 and -180.0 <= lon <= 180.0 and math.isfinite(height)):
        return None
    return RoverPosition(lat, lon, height, "NMEA_GGA", received_utc)


@dataclass(frozen=True)
class StationRecord:
    station_id: str
    ecef_m: tuple[float, float, float]
    reference_frame: str = ""
    coordinate_epoch: str = ""


@dataclass(frozen=True)
class EngineConfig:
    mode: str = MODE_GEOMETRY_ONLY
    allow_experimental: bool = False
    min_stations: int = 3
    freshness_s: float = 300.0
    interval_s: float = 30.0
    max_single_base_m: float = 50_000.0
    spatial_method: str = "planar_lcm"


@dataclass(frozen=True)
class Decision:
    session_id: str
    status: str
    mode: str
    reasons: tuple[str, ...]
    selected_stations: tuple[str, ...]
    inside_hull: bool
    nearest_station_m: float | None
    operational_approved: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "session_id": self.session_id,
            "status": self.status,
            "mode": self.mode,
            "reasons": list(self.reasons),
            "selected_stations": list(self.selected_stations),
            "inside_hull": self.inside_hull,
            "nearest_station_m": self.nearest_station_m,
            "operational_approved": False,
            "classification": "RESEARCH_VALIDATION_ONLY",
        }


@dataclass
class _Session:
    rover: RoverPosition | None = None
    decision: Decision | None = None
    events: list[dict[str, Any]] = field(default_factory=list)


class CorrectionProvider(Protocol):
    """Correction-generation backend invoked by the engine per batch."""

    def generate(
        self, *, rover_ecef_m: tuple[float, float, float], decision: Decision
    ) -> dict[str, Any]: ...


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    """Ray-casting point-in-polygon (standard; boundary counts as inside)."""
    x, y = point
    inside = False
    n = len(polygon)
    for i in range(n):
        x1, y1 = polygon[i]
        x2, y2 = polygon[(i + 1) % n]
        if min(y1, y2) <= y < max(y1, y2) or min(y2, y1) <= y < max(y2, y1):
            if y1 == y2:
                continue
            x_at_y = x1 + (y - y1) * (x2 - x1) / (y2 - y1)
            if x < x_at_y:
                inside = not inside
    return inside


def _convex_hull(points: list[tuple[float, float]]) -> list[tuple[float, float]]:
    """Monotone-chain convex hull (returns CCW hull without repeating start)."""
    pts = sorted(set(points))
    if len(pts) <= 1:
        return pts

    def cross(o: tuple[float, float], a: tuple[float, float], b: tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: list[tuple[float, float]] = []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper: list[tuple[float, float]] = []
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


class NetworkRtkEngine:
    """Rover-aware decision + streaming-state layer over WS4 synchronisation."""

    def __init__(
        self,
        *,
        stations: dict[str, StationRecord],
        config: EngineConfig | None = None,
        provider: CorrectionProvider | None = None,
    ) -> None:
        self._stations = dict(stations)
        self._config = config or EngineConfig()
        self._provider = provider
        self._sync = EpochSynchroniser(interval_s=self._config.interval_s)
        self._monitor = StationMonitor(self._sync, freshness_s=self._config.freshness_s)
        self._sessions: dict[str, _Session] = {}

    # -- rover intake -------------------------------------------------------
    def update_rover(
        self, session_id: str, position: RoverPosition, *, now_utc: datetime
    ) -> Decision:
        session = self._sessions.setdefault(session_id, _Session())
        session.rover = position
        decision = self._decide(session_id, session, now_utc=now_utc)
        session.decision = decision
        session.events.append({"event": "ROVER_UPDATE", **decision.as_dict()})
        return decision

    def update_rover_gga(
        self, session_id: str, sentence: str, *, received_utc: datetime
    ) -> Decision:
        position = parse_gga(sentence, received_utc=received_utc)
        session = self._sessions.setdefault(session_id, _Session())
        if position is None:
            decision = Decision(
                session_id,
                "BLOCKED",
                MODE_GEOMETRY_ONLY,
                ("INVALID_OR_MISSING_GGA_FIX",),
                (),
                False,
                None,
            )
            session.decision = decision
            session.events.append({"event": "ROVER_REJECTED", **decision.as_dict()})
            return decision
        return self.update_rover(session_id, position, now_utc=received_utc)

    # -- observation intake ---------------------------------------------------
    def observe(
        self,
        station_id: str,
        epoch: datetime,
        *,
        constellations: tuple[str, ...] = (),
        arrival_utc: datetime | None = None,
    ) -> Any:
        return self._monitor.observe(
            station_id, epoch, constellations=constellations, arrival_utc=arrival_utc
        )

    def station_statuses(self, *, now_utc: datetime) -> list[dict[str, Any]]:
        return self._monitor.all_statuses(now_utc=now_utc)

    # -- decision ---------------------------------------------------------------
    def _decide(self, session_id: str, session: _Session, *, now_utc: datetime) -> Decision:
        rover = session.rover
        if rover is None:
            return Decision(
                session_id, "BLOCKED", MODE_GEOMETRY_ONLY, ("NO_ROVER_POSITION",), (), False, None
            )
        rover_ecef = rover.ecef()
        usable: list[StationRecord] = []
        for sid, rec in self._stations.items():
            st = self._monitor.station_status(sid, now_utc=now_utc)
            if st["usable"]:
                usable.append(rec)
        # If nothing has been observed yet, fall back to catalogue geometry
        # only for *selection reporting* — usable stays empty and the
        # decision blocks below on INSUFFICIENT_USABLE_STATIONS.
        distances = {
            rec.station_id: ecef_distance_m(
                EcefCoordinate(*rec.ecef_m), EcefCoordinate(*rover_ecef)
            )
            for rec in self._stations.values()
        }
        nearest_id = min(distances, key=lambda sid: distances[sid]) if distances else None
        nearest_m = distances[nearest_id] if nearest_id else None

        if len(usable) < self._config.min_stations:
            # Catalogue-only path (no observations yet): still evaluate hull
            # so operators see geometry, but never approve corrections.
            pool = usable or list(self._stations.values())
            inside = self._inside_hull(rover_ecef, pool) if pool else False
            selected = tuple(sorted(r.station_id for r in pool)) if pool else ()
            return Decision(
                session_id,
                "BLOCKED",
                MODE_GEOMETRY_ONLY,
                ("INSUFFICIENT_USABLE_STATIONS",),
                selected,
                inside,
                nearest_m,
            )

        inside = self._inside_hull(rover_ecef, usable)
        selected = tuple(sorted(r.station_id for r in usable))
        if not inside:
            if nearest_m is not None and nearest_m <= self._config.max_single_base_m:
                return Decision(
                    session_id,
                    "CANDIDATE",
                    MODE_SINGLE_BASE_CANDIDATE,
                    ("OUTSIDE_NETWORK_HULL", "NEAREST_WITHIN_SINGLE_BASE_LIMIT"),
                    selected,
                    False,
                    nearest_m,
                )
            return Decision(
                session_id,
                "BLOCKED",
                MODE_GEOMETRY_ONLY,
                ("OUTSIDE_NETWORK_HULL",),
                selected,
                False,
                nearest_m,
            )
        if self._config.mode != MODE_FIXED_VRS_EXPERIMENTAL or not self._config.allow_experimental:
            return Decision(
                session_id,
                "BLOCKED",
                MODE_GEOMETRY_ONLY,
                ("OPERATIONAL_LOCK_GEOMETRY_ONLY", "ENABLE_EXPERIMENTAL_REQUIRED_FOR_FIXED_VRS"),
                selected,
                True,
                nearest_m,
            )
        return Decision(
            session_id,
            "ELIGIBLE",
            MODE_FIXED_VRS_EXPERIMENTAL,
            ("INSIDE_HULL", "EXPERIMENTAL_OPT_IN"),
            selected,
            True,
            nearest_m,
        )

    def _inside_hull(
        self, rover_ecef: tuple[float, float, float], stations: list[StationRecord]
    ) -> bool:
        if len(stations) < 3:
            return False
        pts = [enu_2d(rec.ecef_m, rover_ecef) for rec in stations]
        hull = _convex_hull(pts)
        if len(hull) < 3:
            return False
        return _point_in_polygon((0.0, 0.0), hull)

    def decide(self, session_id: str, *, now_utc: datetime) -> Decision:
        session = self._sessions.get(session_id)
        if session is None or session.rover is None:
            return Decision(
                session_id, "BLOCKED", MODE_GEOMETRY_ONLY, ("NO_ROVER_POSITION",), (), False, None
            )
        decision = self._decide(session_id, session, now_utc=now_utc)
        session.decision = decision
        return decision

    # -- streaming batch ---------------------------------------------------------
    def process_batch(
        self,
        session_id: str,
        observations: list[tuple[str, datetime, tuple[str, ...], datetime]],
        *,
        now_utc: datetime,
        provider: CorrectionProvider | None = None,
    ) -> dict[str, Any]:
        """Feed one synchronised batch; generate only when eligible & fresh.

        ``observations`` items are (station_id, epoch_utc, constellations,
        arrival_utc). Freshness is judged on arrival times vs ``now_utc``:
        stale batches produce no correction.
        """
        session = self._sessions.setdefault(session_id, _Session())
        events = []
        for station_id, epoch, constellations, arrival in observations:
            events.append(
                self.observe(station_id, epoch, constellations=constellations, arrival_utc=arrival)
            )
        decision = self.decide(session_id, now_utc=now_utc)
        session.decision = decision
        result: dict[str, Any] = {
            "session_id": session_id,
            "decision": decision.as_dict(),
            "sync_events": [
                {"station": e.station_id, "epoch": e.epoch.isoformat(), "kind": e.kind}
                for e in events
            ],
            "correction": None,
        }
        if observations:
            newest_arrival = max(obs[3] for obs in observations)
            age_s = (now_utc - newest_arrival).total_seconds()
            result["newest_arrival_age_s"] = age_s
            if age_s > self._config.freshness_s:
                result["status"] = "BLOCKED_STALE"
                session.events.append({"event": "BATCH_STALE", **decision.as_dict()})
                return result
        if decision.status != "ELIGIBLE":
            result["status"] = decision.status
            session.events.append({"event": "BATCH_BLOCKED", **decision.as_dict()})
            return result
        active_provider = provider or self._provider
        if active_provider is None or session.rover is None:
            result["status"] = "BLOCKED_NO_CORRECTION_PROVIDER"
            session.events.append({"event": "BATCH_NO_PROVIDER", **decision.as_dict()})
            return result
        generated = active_provider.generate(rover_ecef_m=session.rover.ecef(), decision=decision)
        result["correction"] = generated
        result["status"] = str(generated.get("status", "GENERATED"))
        session.events.append(
            {"event": "BATCH_GENERATED", **decision.as_dict(), "correction": generated}
        )
        return result

    def session_events(self, session_id: str) -> list[dict[str, Any]]:
        session = self._sessions.get(session_id)
        return list(session.events) if session else []


class ArchivedFixedVrsProvider:
    """Archived-window Fixed-VRS provider wrapping the validated synthesis.

    Scope is deliberately the single validated configuration family
    (2011-12-05, IGS08, anchor CGGT, GPS): datasets/nav/coords are loaded
    exactly as in `scripts/run_fixed_vrs_validation.py`. Any other window
    returns BLOCKED_UNSUPPORTED_WINDOW instead of improvising. Results are
    labelled EXPERIMENTAL/RESEARCH_VALIDATION by the synthesis itself.
    """

    def __init__(self, data_root: Path, *, stride: int = 30, max_epochs: int = 6) -> None:
        self._data_root = Path(data_root)
        self._stride = stride
        self._max_epochs = max_epochs
        self._cache: dict[tuple[str, ...], Any] = {}

    def _load(self, stations: tuple[str, ...]) -> tuple[dict[str, Any], dict[str, Any], Any]:
        from nlgcp_atmospheric_model.observations import read_rinex2_from_zip
        from nlgcp_atmospheric_model.satellite_geometry import parse_gps_nav_auto

        data_root = self._data_root
        summary_path = data_root / "processed/b04-coordinate-verification/b04_analysis_summary.json"
        coords: dict[str, tuple[float, float, float]] = {}
        if summary_path.is_file():
            b04 = json.loads(summary_path.read_text(encoding="utf-8"))
            coords = {
                st: (
                    float(info["december_2011_igs08"]["ecef_xyz_m"][0]),
                    float(info["december_2011_igs08"]["ecef_xyz_m"][1]),
                    float(info["december_2011_igs08"]["ecef_xyz_m"][2]),
                )
                for st, info in sorted(b04["stations"].items())
                if info["truth_acceptance_december_igs08"]["truth_ready"]
            }
        else:  # repo catalogue fallback (same verified coordinates)
            # Container: catalogues are packaged under the API assets root.
            import os

            assets_root = os.environ.get("NLGCP_API_ASSETS_ROOT", "")
            packaged = (
                Path(assets_root) / "docs/research/b04_station_coordinate_catalogue.csv"
                if assets_root
                else None
            )
            csv_path = (
                packaged
                if packaged is not None and packaged.is_file()
                else _REPO_ROOT / "docs/research/b04_station_coordinate_catalogue.csv"
            )
            with csv_path.open(encoding="utf-8", newline="") as handle:
                for row in csv.DictReader(handle):
                    if row["window"] == "2011_DEC" and row["truth_ready"].lower() == "true":
                        coords[row["station_id"]] = (
                            float(row["x_m"]),
                            float(row["y_m"]),
                            float(row["z_m"]),
                        )
        zip_2011 = data_root / "incoming/southern-nignet/NIGNET2011.zip"
        audit_csv = (
            data_root / "validation/southern-nignet/run-20261030T125136Z/rinex_header_audit.csv"
        )
        members: dict[str, str] = {}
        with audit_csv.open(encoding="utf-8") as handle:
            for row in csv.DictReader(handle):
                if row["observation_date_from_filename"] == "2011-12-05":
                    st4 = row["canonical_station_id"][:4]
                    if st4 in stations:
                        members[st4] = row["relative_path"]
        datasets = {
            st: read_rinex2_from_zip(zip_2011, members[st], st, stride=self._stride)
            for st in sorted(stations)
            if st in members
        }
        nav_dir = (
            data_root
            / "validation/southern-nignet/coordinate-navigation-recovery"
            / "run-20261030T132927Z/navigation-products"
        )
        nav = parse_gps_nav_auto(nav_dir / "brdc3390.11n.Z")
        return coords, datasets, nav

    def generate(
        self, *, rover_ecef_m: tuple[float, float, float], decision: Decision
    ) -> dict[str, Any]:
        from nlgcp_vrs.fixed_vrs import (
            encode_fixed_vrs_to_rtcm,
            resolve_reference_network_iar,
            synthesize_fixed_vrs_from_network_field,
        )

        refs = tuple(s for s in decision.selected_stations)
        # The validated archived configuration uses anchor CGGT within the
        # enclosing quad/dataset; other selections are unsupported here.
        supported = {"ABUZ", "BKFP", "CGGT", "UNEC", "OSGF", "BIDA", "KATS"}
        if not refs or not set(refs).issubset(supported) or "CGGT" not in refs:
            return {"status": "BLOCKED_UNSUPPORTED_WINDOW", "frames": 0}
        cache_key = refs
        coords, datasets, nav = self._load(refs)
        ref_coords = {st: coords[st] for st in refs if st in coords}
        ref_ds = {st: datasets[st] for st in refs if st in datasets}
        if len(ref_coords) < 3 or len(ref_ds) < 3:
            return {"status": "BLOCKED_MISSING_ARCHIVE_INPUTS", "frames": 0}
        network_field = self._cache.get(cache_key)
        if network_field is None:
            network_field = resolve_reference_network_iar(
                anchor_station="CGGT",
                reference_coords=ref_coords,
                reference_datasets=ref_ds,
                nav_records=nav,
                doy=339,
                constellation="G",
                nominal_step_s=30.0 * self._stride,
                iar_stride=2,
                verify_triangle_closures=True,
            )
            self._cache[cache_key] = network_field
        result = synthesize_fixed_vrs_from_network_field(
            experiment_id="ws5_archived_engine",
            target_station_id="WS5ROVER",
            target_ecef_m=rover_ecef_m,
            reference_coords=ref_coords,
            reference_datasets=ref_ds,
            nav_records=nav,
            network_field=network_field,
            doy=339,
            reference_frame="IGS08",
            coordinate_epoch="2011.93149",
            coordinate_provenance="VERIFIED_IGS08_PPP_FLOAT",
            spatial_method="planar_lcm",
            require_interior_hull=True,
            uniform_aux_set_per_epoch=True,
            max_epochs=self._max_epochs,
        )
        out: dict[str, Any] = {
            "status": str(result.status),
            "reason_codes": list(result.reason_codes),
            "inside_hull": bool(result.inside_convex_hull),
            "classification": "RESEARCH_VALIDATION_ONLY",
            "operational_approved": False,
        }
        if result.status.value == "FIXED_VRS_SYNTHESIZED" and result.observations:
            bundle = encode_fixed_vrs_to_rtcm(result)
            summary = bundle.summary_dict()
            out.update(
                frames=int(summary["frame_count"]),
                stream_sha256=summary["stream_sha256"],
                message_numbers=summary["message_numbers"],
            )
        else:
            out["frames"] = 0
        return out
