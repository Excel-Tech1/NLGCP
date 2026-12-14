"""Epoch synchronisation + station availability monitoring (WS4).

Pure, deterministic logic (clock injected by callers) so recorded-stream
ingestion can be verified without a live feed:

* ``EpochSynchroniser`` — per-station monotonic epoch tracking that never
  silently merges incompatible epochs: duplicates, out-of-order arrivals,
  gaps (with missing-epoch estimates) and clock discontinuities are each
  reported as explicit events, never dropped quietly.
* ``common_epochs`` — intersection helper for multi-station alignment.
* ``StationMonitor`` — distinguishes *connected* from *usable*: a station
  is usable only when fresh epochs arrive within the freshness window;
  constellation availability is reported from observed data, UNKNOWN
  otherwise (never invented).

No GNSS mathematics lives here; this is stream bookkeeping with honest
gap accounting, consumed by the WS5 network engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any

ACCEPTED = "ACCEPTED"
DUPLICATE = "DUPLICATE"
OUT_OF_ORDER = "OUT_OF_ORDER"
GAP = "GAP"
CLOCK_DISCONTINUITY = "CLOCK_DISCONTINUITY"


@dataclass(frozen=True)
class SyncEvent:
    station_id: str
    epoch: datetime
    kind: str
    missing_epochs: int = 0
    detail: str = ""


@dataclass
class _StationState:
    seen: dict[datetime, int] = field(default_factory=dict)  # epoch -> count
    last_epoch: datetime | None = None
    first_epoch: datetime | None = None
    accepted: int = 0
    duplicates: int = 0
    out_of_order: int = 0
    gaps: int = 0
    missing: int = 0
    discontinuities: int = 0
    constellations: set[str] = field(default_factory=set)
    last_arrival_utc: datetime | None = None


class EpochSynchroniser:
    """Track per-station epoch streams with explicit gap accounting."""

    def __init__(
        self,
        *,
        interval_s: float = 30.0,
        discontinuity_s: float = 86_400.0,
    ) -> None:
        if interval_s <= 0:
            raise ValueError("interval_s must be > 0")
        self._interval = timedelta(seconds=interval_s)
        self._discontinuity = timedelta(seconds=discontinuity_s)
        self._stations: dict[str, _StationState] = {}

    def _state(self, station_id: str) -> _StationState:
        return self._stations.setdefault(station_id, _StationState())

    def add(
        self,
        station_id: str,
        epoch: datetime,
        *,
        constellations: tuple[str, ...] = (),
        arrival_utc: datetime | None = None,
    ) -> SyncEvent:
        """Register one observation epoch; returns the classified event."""
        st = self._state(station_id)
        st.constellations.update(constellations)
        if arrival_utc is not None:
            st.last_arrival_utc = arrival_utc
        if epoch in st.seen:
            st.seen[epoch] += 1
            st.duplicates += 1
            return SyncEvent(station_id, epoch, DUPLICATE, detail="epoch already accepted")
        if st.last_epoch is not None and epoch < st.last_epoch:
            delta = (st.last_epoch - epoch).total_seconds()
            st.seen[epoch] = 1
            # Backward arrivals are recorded but never move the watermark.
            if delta > self._discontinuity.total_seconds():
                st.discontinuities += 1
                return SyncEvent(
                    station_id, epoch, CLOCK_DISCONTINUITY,
                    detail="backward jump beyond discontinuity threshold",
                )
            st.out_of_order += 1
            return SyncEvent(station_id, epoch, OUT_OF_ORDER)
        st.seen[epoch] = 1
        if st.first_epoch is None:
            st.first_epoch = epoch
        missing = 0
        kind = ACCEPTED
        if st.last_epoch is not None:
            gap_delta = epoch - st.last_epoch
            if gap_delta > self._discontinuity:
                st.discontinuities += 1
                kind = CLOCK_DISCONTINUITY
            elif gap_delta > self._interval * 1.5:
                missing = max(
                    1,
                    round(gap_delta.total_seconds() / self._interval.total_seconds()) - 1,
                )
                st.gaps += 1
                st.missing += missing
                kind = GAP
        st.last_epoch = epoch
        st.accepted += 1
        return SyncEvent(station_id, epoch, kind, missing_epochs=missing)

    def summary(self, station_id: str) -> dict[str, Any]:
        st = self._stations.get(station_id)
        if st is None:
            return {
                "station_id": station_id,
                "accepted": 0,
                "duplicates": 0,
                "out_of_order": 0,
                "gaps": 0,
                "missing_epochs": 0,
                "clock_discontinuities": 0,
                "first_epoch_utc": None,
                "last_epoch_utc": None,
                "constellations": [],
            }
        expected = 0
        if st.first_epoch is not None and st.last_epoch is not None:
            span = (st.last_epoch - st.first_epoch).total_seconds()
            expected = int(span / self._interval.total_seconds()) + 1
        completeness = (st.accepted / expected) if expected > 0 else 0.0
        return {
            "station_id": station_id,
            "accepted": st.accepted,
            "duplicates": st.duplicates,
            "out_of_order": st.out_of_order,
            "gaps": st.gaps,
            "missing_epochs": st.missing,
            "clock_discontinuities": st.discontinuities,
            "first_epoch_utc": st.first_epoch.isoformat() if st.first_epoch else None,
            "last_epoch_utc": st.last_epoch.isoformat() if st.last_epoch else None,
            "expected_epochs": expected,
            "completeness": round(completeness, 6),
            "constellations": sorted(st.constellations),
        }

    def station_ids(self) -> list[str]:
        return sorted(self._stations)


def common_epochs(
    epochs_by_station: dict[str, list[datetime]],
) -> list[datetime]:
    """Epochs present at *every* station (never interpolated or invented)."""
    if not epochs_by_station:
        return []
    sets = [set(v) for v in epochs_by_station.values()]
    return sorted(set.intersection(*sets)) if sets else []


class StationMonitor:
    """Connected-vs-usable station availability (freshness-window based)."""

    def __init__(self, synchroniser: EpochSynchroniser, *, freshness_s: float = 300.0) -> None:
        self._sync = synchroniser
        self._freshness = timedelta(seconds=freshness_s)

    def observe(
        self,
        station_id: str,
        epoch: datetime,
        *,
        constellations: tuple[str, ...] = (),
        arrival_utc: datetime | None = None,
    ) -> SyncEvent:
        return self._sync.add(
            station_id, epoch, constellations=constellations, arrival_utc=arrival_utc
        )

    def station_status(self, station_id: str, *, now_utc: datetime) -> dict[str, Any]:
        summary = self._sync.summary(station_id)
        st = self._sync._stations.get(station_id)  # same package; read-only use
        last_arrival = st.last_arrival_utc if st else None
        connected = last_arrival is not None
        usable = bool(
            last_arrival is not None
            and summary["accepted"] > 0
            and (now_utc - last_arrival) <= self._freshness
        )
        return {
            **summary,
            "connected": connected,
            "usable": usable,
            "freshness_s": self._freshness.total_seconds(),
            "last_arrival_utc": last_arrival.isoformat() if last_arrival else None,
            "constellation_availability": (
                summary["constellations"] if summary["constellations"] else "UNKNOWN"
            ),
        }

    def all_statuses(self, *, now_utc: datetime) -> list[dict[str, Any]]:
        return [
            self.station_status(sid, now_utc=now_utc)
            for sid in self._sync.station_ids()
        ]
