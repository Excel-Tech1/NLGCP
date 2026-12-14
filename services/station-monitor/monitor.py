#!/usr/bin/env python3
"""Station health classifier for the verified coordinate catalogues.

Reads the B-04 (2011) and IGS20 (2024) station coordinate CSVs and emits a
per-station health record. The catalogues are historical provenance, not a
live feed, so every station is honestly classified ``HISTORICAL_ARCHIVE_OFFLINE``
with last-seen/freshness unavailable. The API exposes the same classification
at ``GET /api/v1/stations/health``; this script is the standalone/CLI form
used by operators and tests. It invents no stations, observations, or liveness.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path


def classify(catalogues: list[Path]) -> dict:
    stations: dict[str, dict] = {}
    for path in catalogues:
        with path.open(encoding="utf-8", newline="") as handle:
            for row in csv.DictReader(handle):
                sid = (row.get("station_id") or "").strip().upper()
                if not sid:
                    continue
                entry = stations.setdefault(
                    sid,
                    {
                        "station_id": sid,
                        "classification": "HISTORICAL_ARCHIVE_OFFLINE",
                        "health": "UNAVAILABLE_NO_LIVE_FEED",
                        "live_stream_connected": False,
                        "last_seen_utc": None,
                        "data_freshness": "UNAVAILABLE",
                        "constellation_availability": "UNKNOWN_FROM_CATALOGUE",
                        "epoch_count": 0,
                        "reference_frames": set(),
                        "truth_ready_any": False,
                    },
                )
                entry["epoch_count"] += 1
                frame = row.get("native_frame")
                if frame:
                    entry["reference_frames"].add(frame)
                if str(row.get("truth_ready", "")).lower() == "true":
                    entry["truth_ready_any"] = True
    ordered = []
    for sid in sorted(stations):
        entry = dict(stations[sid])
        entry["reference_frames"] = sorted(entry["reference_frames"])
        ordered.append(entry)
    return {
        "count": len(ordered),
        "live_cors_ingestion_status": "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
        "stations": ordered,
        "operational_approved": False,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalogues", nargs="+", type=Path, help="station catalogue CSV(s)")
    args = parser.parse_args(argv)
    for path in args.catalogues:
        if not path.is_file():
            print(f"catalogue not found: {path}", file=sys.stderr)
            return 2
    print(json.dumps(classify(args.catalogues), indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
