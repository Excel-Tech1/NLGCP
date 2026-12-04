# NLGCP Supervisor Meeting — Presenter Briefing Notes

**Meeting Purpose:** Research progress review, Phase 14D scientific closure briefing, Phase 14E status update, and alignment on Phase 14F, publications, departmental CORS access, and field validation.  
**Presentation:** `NLGCP_Supervisor_Research_Progress_Meeting.pptx` (12 slides)  
**Date Prepared:** 2026-12-04

---

## 1. Opening Statement (30–45 Seconds)

> "Good morning/afternoon, Prof. Thank you for making time for this review. Over the past phases, I have moved the Nigeria GNSS Correction Platform (NLGCP) from early architectural foundations to an independently audited, end-to-end RTCM 3.2 correction-generation and validation pipeline tested on authentic Nigerian NIGNET data. Today I want to present verified experimental results—being completely transparent about both what is scientifically proven and what remains open in Phase 14E—and then get your guidance on eight concrete decisions to guide Phase 14F rover validation, our publication plan, and departmental CORS and field access."

---

## 2. Slide-by-Slide Talking Points & Technical Explanations

### Slide 1 — Project Overview & Research Problem
- **Core message:** NLGCP addresses the gap between Nigeria's sparse national geodetic backbone (`105–520+ km` baselines) under severe equatorial atmospheric dynamics and reliable, auditable local cm-level RTK corrections.
- **Avoid overclaiming:** Explicitly acknowledge NIGNET/OSGoF and commercial networks (SOGPOS, Corslocate). Our contribution is a source-independent, fail-closed, reproducible local correction architecture anchored to verified IGS08/IGS20 frames.
- **Point to the map:** Every station plotted uses verified PRIDE PPP-AR coordinates from our catalogues (`2011 IGS08` and `2024 IGS20`), showing our two Phase 14D baselines (`216.3 km` and `105.6 km`).

### Slide 2 — NLGCP System Architecture
- **Core message:** Strictly separates three planes: (1) Real-time GNSS correction pipeline, (2) Read-only control/observability plane (`FastAPI` + `Next.js` Mission Control 2.0 + `PostGIS`/`NATS`/`Redis`), and (3) Immutable raw data & B-00 provenance archive.
- **Honest status legend:** Point out the four visual states immediately—solid teal (implemented on `127.0.0.1` loopback), dashed amber (Phase 14E WIP), dotted blue (planned Phase 14F / 15–16), coral red (external blockers: live CORS & physical rover).
- **Pre-empt over-interpretation:** Note explicitly that `services/nrtk-engine` is still a C++ health shell, `services/station-monitor` is a placeholder, and Customer Portal CP-01 is a frontend prototype.

### Slide 3 — Development Journey: Phases 14A–14D
- **Core message:** Each sub-phase passed strict regression and archive-integrity gates before advancing:
  - **14A:** Verified immutable archives (`18/18` datasets, `0` SHA-256 mismatches) and deployment/security gaps (`7` open Phase 15 security findings).
  - **14B (`21c1bc9`):** Built loopback RTCM replay orchestrator + read-only `/api/v1/replay/status` + Operations Centre visibility.
  - **14C (`5e2f5c4`):** Wired raw RINEX / Hatanaka `.24D.Z` → Phase 4 QC → RTKLIB → freshly generated RTCM 3.2 (`1005+1074`).
  - **14D + Audit (`9950878`, `27fb3b7`):** Validated positioning accuracy end-to-end and closed with an independent scientific audit.

### Slide 4 — Phase 14D Scientific Validation Results *(Key Technical Slide)*
- **Lead with the formal verdict:** **Phase 14D scientific closure: ACCEPTED WITH DOCUMENTED LIMITATIONS** (`4/4` bit-exact `.pos` SHA-256 reproductions, `0` discrepancies across all 16 full-24h runs).
- **Explicitly separate the 7 measurement types** (professors love this precision!):
  1. *RTCM generation:* `2,881/2,881` frames/day (`1005+1074`), ARP error `0.047–0.062 mm` (within RTCM `0.1 mm` LSB).
  2. *Loopback NTRIP & reconstruction:* `100%` byte-exact, `0` CRC/drops; `convbin` reconstructed `2,880/2,880` RINEX 3.02 epochs (`±9 mm` PR, `±0.2 mm` phase).
  3. *Direct-RINEX vs RTCM parity:* Under `long_baseline_est_stec`, matched-epoch Horizontal Diff RMS was **`0.57–2.52 mm` static** and **`1.52–5.31 mm` kinematic** (`99.24%–99.97%` Q agreement). **Emphasize:** this proves our RTCM/NTRIP pipeline introduces virtually zero degradation—it is *not* millimetre absolute accuracy!
  4. *Absolute accuracy vs PRIDE PPP-AR truth:* `3.88 cm` static / `14.47 cm` kinematic (`216.3 km`) and `2.65 cm` static / `8.28 cm` kinematic (`105.6 km`); guard-validated FIX epochs reached `0.96–2.11 cm` H RMS.
  5. *Position availability:* `100.0%` (`2,880/2,880` valid solved epochs, including FLOAT).
  6. *Guard-validated FIX availability:* `19.55%–36.98%` under `est-stec` (limited by `105–216 km` spacing); `0.00%` under `brdc_saas`.
  7. *`FalseFixGuard`:* Caught and blocked **`49/49` (`100%`)** true wrong-integer false fixes emitted by RTKLIB (up to `10.16 m` 3D) with **`0 / 6,191` accepted escapes** (worst accepted error `4.45 cm` H).
- **Concise G04 forensic explanation:** Under `standard_brdc_saas` on 2024 `EKAK→PHRI`, Direct vs RTCM diverged by `0.323 m` static / `0.830 m` kinematic. Forensics proved zero physical cycle slip on `G04@01:06:00Z` (`ΔGF_raw = +0.050272 m`): MSM4 `0.558 mm` fine-phase quantization alone nudged `ΔGF` to `+0.049895 m` (`+0.049838 m` after `convbin`), crossing RTKLIB's `0.050 m` threshold. Five additional knife-edge crossings (`01:15–02:41Z`) compounded the rest. Threshold sweep (`0.045–0.100 m`) showed raising `pos2-slipthres` degraded absolute accuracy (`0.97→1.88 m` static), proving we must **retain `0.050 m`** and **mandate ionospheric estimation (`est-stec`)** on long equatorial baselines.

### Slide 5 — Current Limitations & Phase 14E Status
- **Be 100% transparent:** Phase 14E is **IN PROGRESS (uncommitted WIP)**—21/21 new unit & API tests pass and a preliminary 35-minute full run has executed, **but it is not ready for closure yet**.
- **Highlight what already works in 14E:**
  - Multi-GNSS RTCM `1006` (`0.171 m` height exact) + `1020` + `1074` + `1084` + `1094` clean round-trip.
  - `2011 ABUZ→OSGF` (`235.6 km`) `G+R`: guard FIX jumped `58.1%→63.0%` static and `52.5%→61.9%` kinematic (`low_sats` rejections dropped `175→0`, `0` escapes, `100%` completeness, `p95=12.93 ms`).
  - Genuine ROTI (`p95 0.21–0.40`, max `2.61 TECU/min`) and `G+E` PDOP drop (`-31% to -32%`).
  - `str2str` loopback pull/push/reconnect PASS (`0` orphans); `rtkrcv` connected (`0` orphans, uncovered wall-clock `adjweek()` replay constraint).
- **Highlight the two exact bugs being fixed before closing 14E:**
  1. Unpaced `8,662`-frame 3-constellation bursts dropped frames (`65.7%–78.7%` completeness) in the bounded loopback queue.
  2. Pinned `RTKLIB v2.4.2-p13` diverged on 2024 `ABFC` Galileo `G+E`/`G+R+E` (`16–23/2,880` epochs solved).

### Slide 6 — Phase 14F: Rover Integration & Positioning Validation
- **Core message:** Phase 14F is **PLANNED (NOT STARTED)** and divided into 3 disciplined gates: Stage 1 (Software rover integration), Stage 2 (Archived departmental CORS + rover evaluation), Stage 3 (Physical rover & field validation).
- **Emphasize the green/red boxes:** Clearly articulating what each stage proves—and *does not* prove—protects scientific credibility and lets us start Stage 1 & Stage 2 immediately while preparing Stage 3 hardware.

### Slide 7 — Publication Strategy
- **Core message:** Two primary papers plus one conditional track:
  - **Paper 1 (Literature Review):** High readiness—can start drafting immediately without waiting for hardware.
  - **Paper 2 (Empirical Platform & Validation):** Strong audited core (14D) + 14E/14F empirical benchmarks.
  - **Optional Paper 3 (Equatorial VRS/IAR):** Only if multi-day CORS data justify a standalone atmospheric/VRS paper.
- **Ask directly for guidance** on writing order, target journals, and whether Paper 2 should wait for Stage 3 physical field data.

### Slide 8 — Deployment Architecture & Estimated Costs
- **Core message:** Hardened Docker Compose on 1–2 VPS nodes (no Kubernetes per ADR-010) once the 7 open Phase 15 security items are closed.
- **Show clear budget separation:**
  - **Cloud Hosting (Official Rates, CBN FX `₦1,384.06/USD` on 2026-12-04, Estimate):** Tier 1 Low-Cost Demo `~$13.50/mo` (`~₦18.7k/mo`, `~$162/yr`) vs Tier 2 Capable Research Pilot `~$98–$108/mo` (`~₦135.6k–₦149.5k/mo`).
  - **Quotation Required (Not Invented):** GNSS rover hardware, field campaign logistics, and Nigerian mobile internet/SIM plans. Departmental rover/CORS access drastically reduces cash cost.

### Slide 9 — Departmental CORS Access Requirements
- **Tone:** Collaborative proposal, never assuming approval.
- **Explain why:** Moving from `105–216 km` NIGNET archives to `<5–30 km` departmental baselines is the single biggest lever for validating operational-grade FIX availability.
- **Walk through the 9 requested items** (emphasizing metadata: coordinates, frame/epoch, antenna model/height, maintenance logs) and ask the 5 direction questions.

### Slide 10 — Proposed Field Validation
- **Emphasize clearly:** Field validation has **NOT YET OCCURRED**.
- **Explain scientific rigor:** Short/zero-baseline control (`<1 km`) + operational survey distances (`5–30 km`), independently verified monument truth (PRIDE PPP-AR + departmental control), dual raw+RTCM logging, and 8 objective quantitative metrics including TTFF, WAN latency, continuity, and cellular data usage (`MB/hr`).

### Slide 11 — Support Required from the Department
- **Frame as discussion requests across 5 buckets:** Technical, Infrastructure, Equipment, Research, and Financial. Highlight zero-cash-cost internal enablers (historical RINEX export + supervised rover loan) first.

### Slide 12 — Decisions & Next Steps
- **Close crisply:** Walk through the 8 numbered decisions and summarize the trajectory: *"From validated correction-generation software towards rover-based empirical evaluation and field validation."*

---

## 3. Anticipated Supervisor Questions & Evidence-Grounded Responses

1. **Q: "Why was your Phase 14D FIX availability only 19.5%–37.0%?"**  
   **A:** Because our available verified Nigerian archives span `105.6 km` (`EKAK→PHRI`) and `216.3 km` (`CGGT→OSGF`)—far beyond standard `<30 km` single-base RTK limits—and Phase 14D used GPS-only L1/L2 (`1074`). Furthermore, our blind `FalseFixGuard` strictly rejected low-satellite and non-persistent epochs (`439` `low_sats` rejections). In our preliminary Phase 14E `G+R` test on `235.6 km`, adding GLONASS already lifted guard-validated kinematic FIX from `52.5%` to `61.9%`. Testing on `<30 km` departmental baselines in Phase 14F will show realistic operational FIX rates.

2. **Q: "Wait—you say 0.57–5.31 mm on Slide 4. Are you claiming millimetre RTK accuracy over 200 km?"**  
   **A:** No—and we separated those metrics explicitly. `0.57–5.31 mm` is **Direct-RINEX vs RTCM-mediated parity** (matched-epoch difference RMS), proving that our RTCM encoding and NTRIP transport preserve the original RINEX information to millimetre level. Our **absolute positioning accuracy** against PRIDE PPP-AR truth is centimetre-level (`2.65–3.88 cm` static, `8.28–14.47 cm` kinematic full-day; `0.96–2.11 cm` during guard-validated FIX).

3. **Q: "Why didn't you just raise RTKLIB's cycle-slip threshold to fix the 2024 G04 divergence?"**  
   **A:** We ran a controlled sensitivity sweep from `0.045 m` to `0.100 m` in the Phase 14D closure audit. While raising `pos2-slipthres` to `0.080–0.100 m` collapsed the Direct-vs-RTCM difference to `0.31–2.70 mm`, it allowed real small slips into the filter and severely degraded absolute positioning (`0.968 m → 1.881 m` static, `1.307 m → 2.855 m` kinematic). Retaining `0.050 m` and using `est-stec` solves the physics properly.

4. **Q: "Is Phase 14E finished? Why show open bugs?"**  
   **A:** No, Phase 14E is actively in progress and uncommitted. Showing the two real defects caught by our own validation harness—the `8,662`-frame unpaced burst drop (`65.7%`) and RTKLIB `v2.4.2-p13`'s Galileo `G+E` divergence—demonstrates that our fail-closed validation gates actually catch real bugs before closure.

5. **Q: "What happens if we cannot get live NTRIP streaming from a departmental CORS right away?"**  
   **A:** Obtaining historical RINEX + station metadata alone immediately unblocks **Phase 14F Stage 2** (archived rover evaluation) and strengthens Paper 2. For Stage 3 physical field testing, we can also discuss running a temporary local reference station on a surveyed campus monument if live CORS NTRIP access takes longer to clear administratively.

6. **Q: "What about VRS? Earlier work did VRS—why did Phase 14D validate single-base RTCM?"**  
   **A:** Earlier sprints (Phase 6/7, B-02, B-03, Fixed-VRS) did validate experimental VRS (`583/583` zero N1 triangle closures and first cm-level guard-validated VRS FIX on 2011 interior hulls), while honestly proving that at `200–520 km` spacing, full-day VRS FIX stays low (`0.5%–7.4%`) and physical-anchor `est-stec` performs better. Phase 14C/14D therefore validated the clean single-base raw-to-RTCM-to-positioning backbone first, while retaining fail-closed hybrid routing (ADR-012) for future denser CORS cells.

---

## 4. Checklist of Decisions to Capture in the Meeting

- [ ] **Decision 1:** Agreement on closing Phase 14E (fix burst drop + Galileo diagnosis + audit) before starting Phase 14F.
- [ ] **Decision 2:** Approval / refinements for the 3-stage Phase 14F scope.
- [ ] **Decision 3:** Publication order (Paper 1 Review first, Paper 2 Empirical scope & target journal).
- [ ] **Decision 4:** Cloud pilot hosting tier (Tier 1 `~$13.50/mo` vs Tier 2 `~$98–$108/mo`) & funding path.
- [ ] **Decision 5:** Departmental CORS station selection, custodian contact, and formal permission pathway.
- [ ] **Decision 6:** Availability and scheduling of a departmental GNSS rover & antenna kit.
- [ ] **Decision 7:** Candidate campus / surveyed control-monument locations for field validation.
- [ ] **Decision 8:** Target fieldwork approval timeline and next supervisor check-in date.
