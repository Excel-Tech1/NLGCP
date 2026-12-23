# Publication 1: Remaining Evidence Gaps Before Journal Submission

This register itemises every `[EVIDENCE REQUIRED]`, `[VALUE REQUIRED]`, and bibliographic verification item remaining in [manuscript.md](manuscript.md).

## 1. Literature & Bibliographic Gaps (Highest Priority for Publication 1)

| Gap ID | Manuscript Section | Missing Evidence / Verification Needed | Action Required |
|---|---|---|---|
| `GAP-P1-01` | Section 2.2 | Primary peer-reviewed citations for FKP (`Wübbena et al., 1996`; `Wanninger, 2004`) and MAC (`Euler et al., 2001`; `Brown et al., 2006`) are not stored with full bibliographic metadata in the repository. | Retrieve verified journal/proceedings metadata and DOIs and add to `references.bib`. |
| `GAP-P1-02` | Section 2.3 | Peer-reviewed references on GLONASS FDMA Inter-Frequency Bias (IFB) handling and RTCM `1230` bias transmission. | Conduct targeted literature search and add verified peer-reviewed citations to `references.bib`. |
| `GAP-P1-03` | Section 2.5 | Systematic peer-reviewed literature on post-2016 NIGNET operational status and developing-region CORS/NRTK deployments (Sub-Saharan Africa, South America, Southeast Asia). | Complete structured literature search (Scopus / Web of Science / IEEE Xplore / FIG) to strengthen the developing-region architectural motivation. |
| `GAP-P1-04` | Section 11 & `references.bib` | `11` cited entries carry `[VERIFICATION REQUIRED]` flags (`Adebomehin 2016`, `ESA gLAB 6.0.0`, `Henning 2014`, `Jatau et al. 2010`, `Landau et al. 2002` DOI, `Leandro et al. 2006`, `Niell 1996`, `RTCM 10403.3`, `RTCM 10410.1`, `Schaer et al. 1998`, `Takasu & Yasuda 2009`). | Verify exact volumes, issue numbers, pages, edition/amendment dates, and DOIs against publisher records. |

## 2. Optional Technical & Operational Clarifications

| Gap ID | Manuscript Section | Missing Evidence | Impact on Publication 1 |
|---|---|---|---|
| `GAP-P1-05` | Section 7.1 | External vault `${NLGCP_DATA_ROOT}` was unmounted during the 2026-12-08 audit, so `nlgcp archive verify --verify-nested` exit `0` is cited from signed Phase 14E closure records (`d1eef15`, `7345899`). | Non-blocking; re-run read-only `nlgcp archive verify --verify-nested` on the host machine before camera-ready submission to confirm zero drift. |
| `GAP-P1-06` | Section 8.3 | Non-cloud pilot budget categories (GNSS rover hardware, Nigerian 4G/5G connectivity, commercial CORS subscription, field campaign) are marked `[VALUE REQUIRED]` (`QUOTATION REQUIRED`). | Non-blocking if Section 8.3 restricts cost discussion to cloud compute feasibility or omits pricing altogether per supervisor preference (`AQ-P1-10`). |
| `GAP-P1-07` | Section 9 | Unimplemented production items (`services/nrtk-engine`, `services/station-monitor`, PostGIS spatial columns, live NATS streaming, `SEC-01` to `SEC-13`, live CORS, physical rover) are **not blockers to publishing an architecture & methodology paper**, provided the manuscript preserves its strict non-operational scope and honest maturity disclosure. | Keep all limitations openly framed in Sections 5, 7, and 9; never weaken safety boundaries. |
