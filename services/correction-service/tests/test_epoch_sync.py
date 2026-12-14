"""WS4 epoch synchronisation + station monitoring tests."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from nlgcp_correction_service.epoch_sync import (
    ACCEPTED,
    CLOCK_DISCONTINUITY,
    DUPLICATE,
    GAP,
    OUT_OF_ORDER,
    EpochSynchroniser,
    StationMonitor,
    common_epochs,
)

T0 = datetime(2024, 1, 26, 0, 0, tzinfo=UTC)


def test_accept_gap_duplicate_out_of_order_and_discontinuity() -> None:
    sync = EpochSynchroniser(interval_s=30.0)
    assert sync.add("ABUZ", T0).kind == ACCEPTED
    assert sync.add("ABUZ", T0 + timedelta(seconds=30)).kind == ACCEPTED
    gap = sync.add("ABUZ", T0 + timedelta(seconds=120))
    assert gap.kind == GAP
    assert gap.missing_epochs == 2  # :60 and :90 absent
    assert sync.add("ABUZ", T0 + timedelta(seconds=120)).kind == DUPLICATE
    assert sync.add("ABUZ", T0 + timedelta(seconds=60)).kind == OUT_OF_ORDER
    jump = sync.add("ABUZ", T0 + timedelta(days=2))
    assert jump.kind == CLOCK_DISCONTINUITY
    s = sync.summary("ABUZ")
    assert s["accepted"] == 4
    assert s["duplicates"] == 1
    assert s["out_of_order"] == 1
    assert s["gaps"] == 1
    assert s["missing_epochs"] == 2
    assert s["clock_discontinuities"] == 1


def test_common_epochs_is_intersection_only() -> None:
    a = [T0, T0 + timedelta(seconds=30), T0 + timedelta(seconds=60)]
    b = [T0 + timedelta(seconds=30), T0 + timedelta(seconds=90)]
    assert common_epochs({"A": a, "B": b}) == [T0 + timedelta(seconds=30)]
    assert common_epochs({}) == []


def test_station_monitor_connected_vs_usable() -> None:
    sync = EpochSynchroniser(interval_s=30.0)
    monitor = StationMonitor(sync, freshness_s=300.0)
    monitor.observe("EKAK00NGA", T0, constellations=("G", "E"), arrival_utc=T0)
    fresh = monitor.station_status("EKAK00NGA", now_utc=T0 + timedelta(seconds=60))
    assert fresh["connected"] is True
    assert fresh["usable"] is True
    assert fresh["constellation_availability"] == ["E", "G"]
    stale = monitor.station_status("EKAK00NGA", now_utc=T0 + timedelta(hours=2))
    assert stale["connected"] is True
    assert stale["usable"] is False
    unknown = monitor.station_status("PHRI00NGA", now_utc=T0)
    assert unknown["connected"] is False
    assert unknown["usable"] is False
    assert unknown["constellation_availability"] == "UNKNOWN"
