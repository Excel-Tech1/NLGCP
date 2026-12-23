# Phase 15: Empirical Research Design — Executive Summary for Research Supervisor

**Document ID:** `NLGCP-P15-SUM-008`  
**Project:** Nigeria GNSS Correction Platform (NLGCP)  
**Prepared For:** Research Supervisor Review & Phase 16 Authorization  
**Audited Baseline:** Committed Phase 14D Scientific Closure Audit (`27fb3b7`) — **ACCEPTED WITH DOCUMENTED LIMITATIONS**  
**Date:** 2026-12-04  

---

## 1. Purpose of This Briefing

Following completion of NLGCP software development through Phase 14D and its independent Scientific Closure Audit (`ACCEPTED WITH DOCUMENTED LIMITATIONS`), **Phase 15** translates the engineering platform into a formal, academically defensible empirical research programme. This briefing summarizes the research problem, three-tier experimental protocol, statistical safeguards, publication roadmap, resource options (**Plan A** vs. **Plan B**), and specific supervisory decisions required before beginning Phase 16 experiments.

> **Scientific Integrity Commitment:** No Phase 16 experiment has been executed yet. All existing numbers below are verified Phase 14D baseline results; all Phase 16 activities are proposed experiments. `OPERATIONAL_APPROVED` remains strictly `FORBIDDEN`.

---

## 2. Verified Research Baseline (Where NLGCP Stands Today)

| Dimension | Established Evidence (`27fb3b7`) | Explicitly Preserved Limitations |
|---|---|---|
| **RTCM 3.2 & Loopback NTRIP Pipeline** | `100%` byte-exact (`2,881/2,881` frames, `0` CRC-24Q errors), `0.047–0.062 mm` ARP accuracy, `100%` `convbin` RINEX 3.02 reconstruction across 24h `2011` (`216.3 km`) and `2024` (`105.6 km`) pairs. | Loopback `127.0.0.1` only (NOT public WAN/cellular); GPS L1/L2 (`1005+1074`) single-base in committed `27fb3b7`. *(Uncommitted Phase 14E multi-GNSS/real-time draft exists in working tree and is excluded until audited.)* |
| **RTCM-to-Direct-RINEX Fidelity** | Under `est-stec`, matched-epoch parity is **`0.57–2.52 mm` static / `1.52–5.31 mm` kinematic** H RMS. Under `brdc_saas` (2024), 6 knife-edge `|ΔGF| ≈ 0.050 m` MSM4 quantization crossings (`0.24–0.43 mm`) causally explained `0.323–0.830 m` float divergence. | Parity proves *transport/encoding fidelity*, **not** standalone absolute accuracy. |
| **Positioning, FIX & `FalseFixGuard`** | `100.0%` (`2,880/2,880`) positioning availability; **`19.514%–36.979%`** guard-validated FIX availability (`0.96–2.11 cm` H RMS) under `est-stec`; `0.000%` under `brdc_saas`. Blind `FalseFixGuard` blocked **`49/49` (`100%`)** true wrong-integer false fixes (up to `10.16 m` 3D) with `0 / 6,191` accepted escapes (max accepted error `4.45 cm` H). | `100%` positioning availability is **NOT** `100%` FIX availability. Sparse `105–216 km` spacing limits full-day FIX; two dry-season historical dates do not generalize to all Nigerian seasons; guard reduces risk empirically without mathematical guarantee. |
| **Physical Rover & Live CORS** | **Not yet tested** (`BLOCKED_HARDWARE_ACCESS`, `BLOCKED_EXTERNAL_ACCESS`, 7 open security items `SEC-01..13`). | Deliberately isolated into prospective **Phase 16.3** so core software and archived-data research proceeds immediately. |

---

## 3. Central Research Problem & Questions

**Core Research Problem:** Can an open, locally adapted, fail-closed GNSS correction architecture (NLGCP) deliver standards-compliant RTCM 3.2 corrections with millimeter-level observation fidelity, low bandwidth overhead, and false-fix-protected positioning across Nigeria's sparse (`100–250+ km`) equatorial CORS baselines and constrained network environments?

- **RQ-1 (Integrity & Fidelity — H1):** Does RTCM-mediated processing achieve millimeter-level non-inferiority ($\text{RMS}_{\Delta H} < 10\text{ mm}$) vs. direct RINEX under `est-stec`, and when do MSM4 quantization boundaries trigger divergence?
- **RQ-2 (Bandwidth & Overhead):** What wire bitrate (`bit/s`), 24h mobile data volume (`MB`), and compute overhead occur across RTCM profiles, cadences, and constellations?
- **RQ-3 (Archived Nigerian Baselines — H2, H3):** Across multi-season (`≥12` days) Nigerian and IGS baselines (`<30 km` to `470 km`), what accuracy, expected-epoch FIX availability, and `FalseFixGuard` false-fix suppression are achieved across single-base (`brdc_saas` vs. `est_stec`) and Fixed-VRS architectures?
- **RQ-4 (Network Resilience & Multi-GNSS — H4, H5):** How do controlled synthetic latency, packet loss, bandwidth throttling, and disconnections degrade `age_s`, FIX continuity, and recovery—and (post-Phase 14E audit) how much does multi-GNSS (`G+R+E`) raise FIX availability?
- **RQ-5 (Prospective Field Validation — Phase 16.3):** When connected to an authorized Nigerian CORS and physical RTK rover over live cellular networks, does NLGCP achieve ISO 17123-8 repeatable accuracy against independent 24h `PRIDE PPP-AR` monument truth?

---

## 4. Three-Tier Experimental Programme (Phases 16.1 – 16.3)

1. **Phase 16.1 — Software-Based Evaluation (Zero Hardware Needed; 4–5 weeks):** 10 reproducible experiments (`EXP-16.1-01..10`) covering RTCM integrity, loopback NTRIP, paired Direct-vs-RTCM parity, wire bandwidth profiling, controlled synthetic WAN impairment (`SYNTHETIC NETWORK IMPAIRMENT` strictly separated from field data), strategy/VRS comparison, `FalseFixGuard` ablation, and (post-14E closure) multi-GNSS & `str2str`/`rtkrcv`.
2. **Phase 16.2 — Archived CORS & Rover Evaluation (Zero Hardware Needed; 5–6 weeks):** Unlocks the **already-archived 2024 NIGNET vault** (`1,290` station-days, `198` days with `≥4` stations on disk) by running `PRIDE PPP-AR 3.2.8` truth verification across `12–16` multi-season days (Harmattan, Equinoxes, Wet Season), plus free public IGS `<30 km` and `1 Hz` controls (`EXP-16.2-01..05`).
3. **Phase 16.3 — Physical CORS & Rover Field Evaluation (Prospective Plan B; 6–8 weeks post-procurement):** ISO 17123-8–aligned HIL + static monument repeatability + safe cellular interruption + kinematic stop-and-go protocol (`EXP-16.3-01..04`). **Strictly non-blocking to Phases 16.1 & 16.2.**

---

## 5. Statistical & Reproducibility Rigor

- **Anti-Pseudoreplication:** Consecutive GNSS epochs are strongly autocorrelated. We enforce paired **Moving-Block Bootstrap** (Künsch, 1989; `B=5,000`), independent daily-summary **Wilcoxon Signed-Rank** tests with **Holm-Bonferroni** family-wise error control (Holm, 1979), arc-level exact upper bounds for `0`-escape `FalseFixGuard` counts, **Jonckheere-Terpstra** trend tests for impairment sweeps, and **Kaplan-Meier** survival curves for censored TTFF/recovery times.
- **Full Lineage:** Every run carries a unique ID (`EXP-16.x-yy-YYYYMMDDTHHMMSSZ-uuid`), `config_sha256`, clean Git commit SHA, pinned binary SHA-256 (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB v6.0.0`), and script-generated tables/figures verified by `.venv/bin/nlgcp archive verify --verify-nested`.

---

## 6. Resource Options & Publication Roadmap

| Option | Phases Executed | Hardware / External Cash Needed | Realistic Publications Supported | Total Duration (to Submission) |
|---|---|---|---|---|
| **Plan A (Minimum Viable Research)** | `15 -> 16.1 -> 16.2 -> 17 -> 18` | **`$0` hardware** (uses existing workstation, local 2011/2024 archives, free public IGS/WUM products; optional backup SSD `Quotation required`) | **PUB-1** (Critical Literature Review) + **PUB-2** (Flagship Empirical Paper) + optional **PUB-3** (Resilience & Multi-GNSS if 14E closed) | **~18–23 weeks** (Phases 16.1–18) |
| **Plan B (Extended Research)** | Plan A + `16.3` (Physical Rover + Live CORS) | Rover kit, live CORS subscription/MoU, hardened VPS, fieldwork logistics (**`Quotation required`**) | Plan A + **PUB-4** (Physical CORS-to-Rover Field Validation) | Plan A + **6–8 weeks** field execution (plus external MoU/procurement lead time) |

---

## 7. Decisions Requested from Research Supervisor

1. **Approve Phase 15 Research Design & Scope:** Confirm Plan A as the guaranteed thesis/publication backbone with Plan B (Phase 16.3) tracked as an asynchronous, non-blocking extension.
2. **Disposition of Uncommitted Phase 14E Draft:** Decide whether to (a) commit, verify, and run a formal closure audit on the uncommitted Phase 14E multi-GNSS/real-time draft before Phase 16.1 (unlocking `EXP-16.1-05`, `EXP-16.1-10`, and `PUB-3`), OR (b) freeze Phase 16.1 strictly on the committed GPS-only Phase 14D baseline (`27fb3b7`).
3. **Institutional Support Letters (if pursuing Plan B):** Endorse formal data/CORS introduction letters to OSGoF (NIGNET) and/or university surveying department for future RTK rover equipment loan and fieldwork ethics exemption.
4. **Authorize Phase 16.1 Launch:** Provide explicit written go-ahead before any Phase 16 experiment scripts are executed.
