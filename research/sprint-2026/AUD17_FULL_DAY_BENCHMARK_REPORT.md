# AUD-17 Full-Day Processing Benchmark Report (2026-12-25)

**Result: full-day (2,880-epoch) manager-pipeline processing completes in
~8 s/run without OOM, but presses the API container's 512 MiB memory cap
(cgroup peak = limit).** Owner decision required on cap/scope (below).
D12 remains PASS* (short-run scope) until that decision.

## Method (honest deviations from Phase 3 §8 procedure)
- Prescribed dataset (2024 DOY026 EKAK→PHRI, ADR-014 parity) is **not staged**
  on the VM (curated root = preregistered sample only). Benchmark instead used
  the staged authentic **2024 DOY011** set (EKAK/PHRI/ABFC/MGBO + BRDC0011,
  QC ACCEPT both stations, 2,880 epochs, 100% availability — DOY001/051/061…
  were screened and correctly QC-REJECTED for truncation).
- Executed **inside the deployed API container** via `GnssProcessingManager`
  directly (custom dataset spec mirroring the 2024 spec) — same pipeline the
  HTTP API invokes, minus the HTTP layer (no credential values read/used).
  Config: `SINGLE_BASE_RTCM`, EKAK→PHRI, `max_epochs=None` (full day),
  static ×2 + kinematic ×1.
- Memory sampled externally (cgroup `memory.current`, 5 s) + `memory.peak` read after.

## Results (all runs `CORRECTION_GENERATION_COMPLETED`, all stages COMPLETED)
| Run | Mode | Wall | Frames | RTCM output |
|---|---|---|---|---|
| proc-…073950Z-f7b0481a | static | 8.18 s (manifest 8.146 s) | 2,881 | 535,684 B `cc30f391…` |
| proc-…073958Z-94c119a9 | static repeat | 7.65 s (7.616 s) | 2,881 | **byte-identical** `cc30f391…` |
| proc-…074006Z-f8d9a49c | kinematic | 8.05 s (8.017 s) | 2,881 | **byte-identical** `cc30f391…` |

- QC: EKAK+PHRI ACCEPT (2,880 epochs observed) on DOY011.
- Disk: ~32 MB per run under `processed/api-runs/`.
- Memory: sampled peak 502.1 MiB; cgroup `memory.peak` = **536,870,912 B =
  the 512 MiB compose limit exactly** → runs completed without OOM-kill
  (API still healthy) but at the cap. Baseline idle ≈ 64 MiB.
- Repeatability: RTCM bytes identical across repeats/modes; artifact JSON
  differs only by run_id/timestamps (expected).

## Defect found and fixed (owner-approved)
First attempts failed closed: staged BRDC files were mode 400 (owner-only),
unreadable by API UID 65532. With owner approval, `chmod o+r` applied to the
24 staged BRDC files (public broadcast ephemeris; 400→404, no ownership/content
changes). Obs files were already 444. Deployed processing now works for all
staged DOYs. Manifests of failed attempts retained under `processed/api-runs/`.

## Limitations
- Not an ADR-014 parity replication (different day; manager config, no
  `run_rtklib_baseline`, so no FIX/RMS comparison vs archived 026 metrics).
- Memory peak-at-limit means full-day headroom is unproven; raising the API
  memory limit in compose + redeploy is the clean fix if full-day becomes routine.
- Screening runs (1-epoch, 12 DOYs) also wrote small run dirs under api-runs.

## Recommendation
Owner decision: (a) accept full-day scope as-is (works, ~8 s, at-cap memory),
(b) raise API memory limit (e.g. 512M→1G in `compose.deploy.yml`) + redeploy
for headroom, or (c) retain short-run-only scope. Until then D12 stays
PASS* with the validated scope = short runs, and full-day is demonstrated
feasible-but-at-cap, not declared validated routine operation.
Evidence on VM: `~/nlgcp-deploy/D08-evidence-20261224/benchmark-aud17.log`,
`run_benchmark.py`, `benchmark_aud17.py`, `screen_doys.py`.

## Resolution (2026-12-25, owner chose option b)
API memory limit raised 512M → 1G in `compose.deploy.yml` (commit `a847f12`),
redeployed (exit 0, only `api` recreated, `MemoryLimit=1073741824`, `/health`
200). Benchmark re-run on the new container: 3 full-day runs completed
(~7.9 s each, RTCM byte-identical), sampled peak 327 MiB, cgroup
`memory.peak` = 377,163,776 B (~360 MiB) — **well under the 1 GiB cap**.
D12 remains PASS* pending the owner's formal scope acceptance for routine
full-day reliance; the resource blocker is resolved.

**Owner acceptance recorded 2026-12-25:** owner directed "carry on" after
the recommendation presentation — full-day scope accepted within the
existing API 1..2880 bound at the raised 1G limit. D12 → PASS. This accepts
the benchmarked manager-pipeline full-day shape (DOY011 evidence); it does
not validate operational/Network-RTK use.
