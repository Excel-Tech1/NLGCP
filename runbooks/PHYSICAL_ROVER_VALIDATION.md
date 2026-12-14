# Physical Rover Validation Runbook (WS7 — readiness package)

Status: **PREPARED, NOT EXECUTED.** No physical receiver or surveyed field
control is available to this programme today (`BLOCKED_HARDWARE_ACCESS`,
Phase 16 Not Started). This runbook defines exactly what to bring, how to
occupy control, what to log, and how to preserve evidence so that the first
field campaign produces admissible results without improvisation.
`OPERATIONAL_APPROVED = FORBIDDEN` — field validation is research
validation, not service launch.

## 1. Hardware inventory (procure/confirm before any field day)

| Item | Minimum requirement (tied to WS3–WS6 streams) |
|---|---|
| Rover receiver | Multi-frequency (L1/L2 minimum; L5/E5a preferred), GPS+GLONASS+Galileo tracking, RTCM 3.2 MSM decoder accepting 1005/1006, 1020, 1074/1084/1094, NTRIP v2 client ( caster/GGA push ), raw RINEX logging at 1–30 s, internal/external position logging with fix status + correction age |
| Rover antenna | Geodetic choke-ring or calibrated survey antenna with ANTEX model + ARP offset documented (model, serial, ΔH/ΔE/ΔN) |
| Reference side | Either (a) physical base receiver at a verified station/control point streaming RTCM, or (b) the WS3/WS5 loopback-lab streams replayed/driven through the authenticated caster (WS6 TLS/plain per receiver capability — record which) |
| Power/comms | Batteries/power bank sized for full occupation + comms bearer (4G/Wi-Fi hotspot) with signal log; spare cables |
| Survey kit | Tripod/tribrach with optical plummet, tape/range pole for antenna height (slant/vertical recorded), compass/photos for setup record |
| Control documentation | Per §2 — no occupation without a control record sheet |

Record for every item: make, model, serial, firmware, antenna model/serial,
calibration reference. Station receivers in the catalogues (e.g. Septentrio
PolarX5-class at CORS sites) are *station* equipment records, not rover
stock — do not assume borrowability without written permission.

## 2. Independent field control (mandatory)

- At least **two** independently surveyed control points per campaign area,
  coordinates **not** derived from the platform under test.
- Acceptable sources, in order of preference: (1) existing verified
  station ARP coordinates (B-04/IGS20 catalogues, frame+epoch recorded)
  with a documented occupation procedure transferring ARP→antenna setup;
  (2) new static occupations processed with PRIDE PPP-AR 3.2.8 against
  IGS/CODE final products (≥2 h static, independent processing record).
- Record per point: coordinates (ECEF + lat/lon/h), reference frame +
  coordinate epoch, survey method, antenna reference point, antenna height
  measurement procedure, estimated uncertainty, photos.
- The platform's own output must never serve as its truth.

## 3. Experiment matrix (minimum admissible set)

For each session record: date (UTC), control point, baseline distance to
reference (computed, not estimated), mode (static ≥30 min / kinematic with
known trajectory stops), corrections source (physical base / WS5 archived
replay via caster — label honestly), receiver settings file saved.

| Axis | Levels (minimum) |
|---|---|
| Baseline | ~1–5 km (short control), 10–50 km, 50–150 km, >150 km if logistics permit |
| Mode | static, kinematic (stop-and-go on control) |
| Repetition | ≥2 occupations per (baseline × mode), different times of day (include post-sunset ionosphere window if claiming equatorial robustness) |

Metrics per occupation (from receiver logs + independent scoring script —
write the scorer before the campaign, test it on Phase 14D/E `.pos` files):
horizontal/vertical error vs control (RMS, max, %fix), FIX/FLOAT transition
times (TTFF), correction age distribution, satellite count/PDOP at fix,
position scatter/stability, interruption/reconnection events, multipath
environment note (open sky vs obstructed).

## 4. Evidence preservation layout

New directory per campaign under the data root (never inside raw archives,
never overwriting prior results):

```
${NLGCP_DATA_ROOT}/processed/field-validation/<run-id>/
  control/        control record sheets, PRIDE outputs, photos (hashed)
  rover/          raw RINEX, receiver logs/settings exports
  corrections/    RTCM stream log received by rover (+ sha256)
  base/           base RINEX/RTCM log if physical base used
  scoring/        scorer version, config, per-occupation results, plots
  manifest.json   run_id, hardware inventory, software versions (RTKLIB
                  v2.4.2-p13 / receiver firmware), timestamps, operators
```

Hash every file (sha256 manifest); retain raw observations unmodified.
Negative/interrupted occupations are results too — preserve and report them.

## 5. Pre-flight checklist (all must pass before travelling)

- [ ] Rover decodes a WS6 loopback TLS/plain test stream in the lab (record receiver+firmware+outcome — this also closes the WS6 Go-client interop gap if the rover is the tester)
- [ ] Antenna height procedure rehearsed; record sheet printed
- [ ] Control coordinates + frame/epoch printed and independently checked
- [ ] Scorer dry-run on Phase 14D/E `.pos` files passes
- [ ] Storage, power, comms bearer tested; caster credentials issued (hashed store, WS6) — never shared/default passwords
- [ ] Abort criteria agreed (weather, control access denied, comms loss > threshold → stop, preserve logs, report honestly)

## 6. Reporting

Update `research/sprint-2026/PHASE_07_PHYSICAL_ROVER_VALIDATION.md` with a
new dated section per campaign: methodology, hardware, control provenance,
per-occupation metrics with uncertainties, limitations. Accuracy language
must carry dataset/day/baseline scope exactly as in Phase 14D/E practice.
No operational claim may be made from field validation alone (WS6 gates +
ADR still required for any staging/public step).
