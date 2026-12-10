# Design and Development of a Locally Adaptable GNSS Correction Platform for Network RTK Services in Nigeria

**Authors:** `[AUTHOR CONFIRMATION REQUIRED: Insert full author list, institutional affiliations, ORCID identifiers, and corresponding author contact details.]`

**Manuscript Status:** Complete First Draft for Author and Supervisor Review (Generated 8 December 2026 against repository branch `phase14/multignss-realtime-ntrip-validation`, commit `a7330a2`)

**Operational Governance Notice:** This manuscript reports an implemented research and laboratory correction-platform architecture (`OPERATIONAL_APPROVED = FORBIDDEN`). It does not claim commercial production readiness, live Nigerian CORS ingestion, or physical rover field validation.

---

## Abstract

Centimetre-level Real-Time Kinematic (RTK) positioning relies on dense Continuously Operating Reference Station (CORS) networks and low-latency differential correction transport. In Nigeria, the national geodetic network (NIGNET) provides essential reference-frame anchoring, yet verified inter-station spacings of 105.6 km to 1,029.0 km, intense equatorial ionospheric variability, steep coastal-to-inland wet tropospheric gradients, and fragmented CORS access prevent the direct transplantation of monolithic temperate-latitude Network RTK (NRTK) architectures. This paper presents the design, engineering methodology, and implementation of the Nigeria Localised GNSS Correction Platform (NLGCP), an open-source, locally adaptable correction-platform engineering framework supporting phased NRTK research and future operational services in Nigeria. Guided by twelve Architecture Decision Records (ADR-001 to ADR-012) and pilot-derived parameterisation, NLGCP enforces a four-plane architecture separating immutable raw observation provenance, offline scientific validation, real-time correction encoding and loopback transport, and a read-only web and Application Programming Interface (API) control plane. Unmodified, cryptographically pinned scientific engines (RTKLIB v2.4.2-p13, PRIDE PPP-AR 3.2.8, and ESA gLAB 6.0.0) are integrated with fourteen Python research packages, a Go NTRIP ingestion client, a loopback NTRIP v2.0/v1.0 caster, a PostgreSQL/PostGIS schema enforcing operational-promotion blocks via SQL CHECK constraints, a read-only FastAPI control plane, a Next.js interface, and a JSON Schema reproducibility archive. Verification confirms 945 passing Python tests, 307 strictly typed modules, 66 frontend tests, 30 Go tests, and 15/15 laboratory system checks. Unimplemented C++ daemons, fail-closed operational VRS models, absent PostGIS geometry columns, thirteen open security findings, blocked external CORS access, and absent physical rover validation remain explicitly documented.

**Keywords:** Global Navigation Satellite Systems (GNSS); Network Real-Time Kinematic (NRTK); Continuously Operating Reference Stations (CORS); Virtual Reference Station (VRS); RTCM; NTRIP; Nigeria.

---

## 1. Introduction

High-accuracy positioning derived from Global Navigation Satellite Systems (GNSS) underpins modern geodetic control, cadastral surveying, transport infrastructure engineering, precision agriculture, hydrography, and deformation monitoring (Teunissen and Montenbruck, 2017). Whereas standalone code-based Single-Point Positioning (SPP) provides metre-level accuracy, carrier-phase differential techniques such as Real-Time Kinematic (RTK) positioning resolve double-differenced integer carrier-phase ambiguities to achieve centimetre-level accuracy in real time (Teunissen, 1995; Teunissen and Montenbruck, 2017). Conventional single-baseline RTK uses observations transmitted from one physical reference station to a roving receiver. Because spatially correlated orbit, ionospheric, and tropospheric errors decorrelate with baseline length, single-baseline ambiguity resolution degrades rapidly beyond approximately 10 km to 30 km, particularly under active ionospheric conditions (Teunissen and Montenbruck, 2017; Henning, 2014).

Network RTK (NRTK) extends centimetre-level carrier-phase positioning across wider areas by combining observations from a network of Continuously Operating Reference Stations (CORS) to resolve inter-station ambiguities, model spatial atmospheric error gradients, and deliver localised differential corrections to roving receivers (Landau et al., 2002; Teunissen and Montenbruck, 2017). Operationally, differential observations and station metadata are encoded according to Radio Technical Commission for Maritime Services (RTCM) Version 3 standards (RTCM Special Committee No. 104, 2016) and distributed over Internet Protocol links using the Networked Transport of RTCM via Internet Protocol (NTRIP) (Weber et al., 2005; RTCM Special Committee No. 104, 2011).

Deploying such services in Nigeria presents structural geodetic, geophysical, and infrastructural constraints that differ fundamentally from those of dense mid-latitude networks in Europe, North America, or East Asia. The Office of the Surveyor General of the Federation (OSGoF) established the Nigerian Permanent GNSS Network (NIGNET) to modernise the national geodetic reference frame and contribute to the African Geodetic Reference Frame (AFREF) (Jatau et al., 2010). However, a national geodetic backbone and an operational centimetre-level RTK service impose distinct requirements on station density, stream continuity, metadata traceability, and integrity governance. Direct audits of archived Nigerian NIGNET observations conducted within the NLGCP programme reveal inter-station baselines ranging from 105.6 km to 1,029.0 km across four verified stations in 2024 and 188.1 km to 1,218.7 km across nine verified stations in 2011. Furthermore, Nigeria spans low geomagnetic latitudes (approximately 4.8 deg N to 12.5 deg N) beneath the Equatorial Ionisation Anomaly (EIA), where post-sunset ionospheric irregularities and large Total Electron Content (TEC) gradients severely disturb carrier-phase observations (Bolaji et al., 2012; Pi et al., 1997). In parallel, seasonal Harmattan conditions produce steep meridional wet tropospheric delay contrasts between the humid southern coast and the arid northern interior. Operational CORS access in Nigeria is also fragmented across public institutional infrastructure (NIGNET) and emerging private networks, while historical observation archives exhibit unverified header coordinates and intermittent dual-frequency receiver outages.

These realities motivated the development of the Nigeria Localised GNSS Correction Platform (NLGCP). Rather than assuming that a single sparse national CORS network can support homogeneous nationwide Virtual Reference Station (VRS) corrections, NLGCP is designed as a locally adaptable, source-independent, fail-closed correction-platform engineering framework structured around bounded regional service cells. Crucially, this paper distinguishes the implemented engineering framework and laboratory-verified components from a future operational commercial NRTK service. Operational correction promotion remains strictly forbidden (`OPERATIONAL_APPROVED = FORBIDDEN`) pending security remediation, external CORS onboarding, and physical field validation.

This study addresses four research questions:

- **RQ1:** What technical and architectural requirements should guide the development of a locally adaptable GNSS correction platform for Nigeria?
- **RQ2:** How can open-source GNSS processing technologies and locally available GNSS infrastructure be integrated into a modular correction platform?
- **RQ3:** What engineering approaches support reproducibility, extensibility, and future Network RTK service delivery?
- **RQ4:** What implementation limitations remain before NLGCP can support operational Network RTK services?

To maintain clear scholarly boundaries and avoid redundant publication, this manuscript focuses strictly on system architecture, design methodology, software implementation, engineering trade-offs, reproducibility governance, and subsystem maturity. Comprehensive empirical multi-GNSS positioning benchmarks, RTCM bit-level quantisation analyses, six-level NTRIP validation results, and statistical evaluations are reported independently in the companion experimental study (`Publication 2`).

The principal contributions of this manuscript are fourfold: (1) a four-plane, fail-closed GNSS correction-platform architecture separating immutable provenance, offline scientific validation, real-time correction transport, and read-only control-plane observability; (2) a source-independent, locally adaptable service-cell design incorporating pilot-derived parameterisation and hybrid VRS-to-single-base fallback; (3) a non-destructive software integration pattern coupling unmodified, cryptographically pinned open-source GNSS engines with modular quality control, offline Network Integer Ambiguity Resolution (IAR), RTCM 3.2 encoding, and loopback NTRIP delivery; and (4) a transparent, evidence-gated maturity assessment and machine-readable provenance framework that explicitly separates verified software engineering from unverified operational readiness.

---

## 2. Literature Review and Technical Background

### 2.1 GNSS Correction Services and Single-Baseline RTK

High-precision relative GNSS positioning exploits carrier-phase and code-pseudorange observations collected simultaneously at a known reference station $r$ and an unknown rover $u$. For a given satellite $s$ and frequency band $k$ with wavelength $\lambda_k$, the fundamental code pseudorange $P_{k,r}^s$ and carrier-phase $L_{k,r}^s$ (expressed in metres) observation equations are formulated as (Teunissen and Montenbruck, 2017):

$$P_{k,r}^s = \rho_r^s + c(dt_r - dt^s) + T_r^s + \gamma_k I_{1,r}^s + b_{k,r} - b_k^s + \varepsilon_{P,k}$$

$$\Phi_{k,r}^s = \lambda_k L_{k,r}^s = \rho_r^s + c(dt_r - dt^s) + T_r^s - \gamma_k I_{1,r}^s + \lambda_k N_{k,r}^s + B_{k,r} - B_k^s + \varepsilon_{\Phi,k}$$

where $\rho_r^s$ is the geometric range, $c$ is the speed of light in vacuum, $dt_r$ and $dt^s$ are receiver and satellite clock offsets, $T_r^s$ is the slant tropospheric delay, $I_{1,r}^s$ is the first-order slant ionospheric delay on frequency $f_1$, $\gamma_k = (f_1 / f_k)^2$ is the frequency-scaling factor, $N_{k,r}^s$ is the integer carrier-phase ambiguity, $b$ and $B$ denote hardware code and phase biases, and $\varepsilon$ denotes multipath and measurement noise.

Forming double differences ($\nabla\Delta$) across two stations $(r, u)$ and two satellites $(s, q)$ eliminates satellite and receiver clock offsets and, for Code Division Multiple Access (CDMA) constellations, cancels receiver and satellite hardware biases:

$$\nabla\Delta \Phi_{k,ru}^{sq} = \nabla\Delta \rho_{ru}^{sq} + \nabla\Delta T_{ru}^{sq} - \gamma_k \nabla\Delta I_{1,ru}^{sq} + \lambda_k \nabla\Delta N_{k,ru}^{sq} + \nabla\Delta \varepsilon_{\Phi,k}$$

Over short baselines (typically under 10 km to 20 km under quiet ionospheric conditions), $\nabla\Delta T_{ru}^{sq}$ and $\nabla\Delta I_{1,ru}^{sq}$ largely cancel, enabling rapid integer ambiguity estimation via the Least-squares Ambiguity Decorrelation Adjustment (LAMBDA) method (Teunissen, 1995) and acceptance validation via the ambiguity ratio test (Teunissen and Verhagen, 2009). Over baselines exceeding 50 km to 100 km, differential ionospheric and tropospheric residuals reach decimetre-to-metre levels, preventing standard broadcast-model ambiguity resolution and increasing the risk of wrong-integer false fixes unless atmospheric states are explicitly estimated or spatially modelled.

### 2.2 Network RTK Architectures: VRS, FKP, and MAC

To overcome single-baseline distance constraints, NRTK processes observations from three or more surrounding CORS stations whose precise coordinates are known in a consistent geodetic frame (Teunissen and Montenbruck, 2017). Once inter-station double-differenced integer ambiguities are resolved across the reference network, spatially correlated ionospheric (dispersive) and tropospheric/orbital (non-dispersive) residuals are extracted and interpolated to the user domain. Three classical Observation Space Representation (OSR) dissemination concepts dominate operational NRTK services:

1. **Virtual Reference Station (VRS):** The rover transmits its approximate position via an NMEA GGA sentence to the service centre, which synthesises virtual raw-format GNSS observations at a virtual location $V$ near the rover by geometrically translating observations from a physical anchor station $A$ and adding spatially interpolated atmospheric corrections (Landau et al., 2002). Standard commercial rovers process VRS streams identically to short single-baseline RTK without requiring NRTK-specific rover firmware, at the cost of bidirectional server state per active rover session.
2. **Flächenkorrekturparameter (FKP):** The network broadcasts physical reference-station observations alongside horizontal linear surface gradients (area correction parameters) describing dispersive and non-dispersive error planes via RTCM 1034 and 1035 messages `[EVIDENCE REQUIRED: Verify primary peer-reviewed FKP citations, e.g., Wübbena et al. (1996) and Wanninger (2004), before journal submission.]`. FKP supports unidirectional broadcast scalability but assumes planar atmospheric error surfaces and requires FKP-capable rover firmware.
3. **Master-Auxiliary Concept (MAC):** The network transmits full observations for a master station together with compact coordinate and dispersive/non-dispersive correction differences for auxiliary stations via RTCM 1014 to 1017 messages `[EVIDENCE REQUIRED: Verify primary peer-reviewed MAC citations, e.g., Euler et al. (2001) and Brown et al. (2006), before journal submission.]`, delegating spatial interpolation to the rover.

In parallel, State Space Representation (SSR) and Precise Point Positioning with Ambiguity Resolution (PPP-RTK) broadcast individual satellite orbit, clock, bias, and regional atmospheric grids (IGS Real-Time Service Formats; Teunissen and Montenbruck, 2017). Within NLGCP's Baseline v1.0 strategy, VRS is selected as the target NRTK research representation because it maximises compatibility with standard single-baseline RTK rovers, while FKP and MAC remain conceptual and unimplemented, and SSR/PPP-RTK is deferred beyond the initial platform scope.

### 2.3 Multi-GNSS Processing and Equatorial Atmospheric Error Modelling

Combining observations from GPS, GLONASS, Galileo, and BeiDou increases satellite availability, strengthens receiver-satellite geometry (reducing Position Dilution of Precision, PDOP), and accelerates ambiguity resolution when receiver biases and signal structures are modelled consistently (Odolinski et al., 2015; Teunissen and Montenbruck, 2017). Unlike CDMA constellations (GPS, Galileo, BeiDou), legacy GLONASS employs Frequency Division Multiple Access (FDMA), requiring per-satellite Frequency Channel Numbers (FCNs) $k \in [-7, +6]$ to compute exact signal wavelengths and inducing receiver-dependent Inter-Frequency Code and Phase Biases (IFBs) that complicate integer ambiguity fixing across heterogeneous receivers (Teunissen and Montenbruck, 2017) `[EVIDENCE REQUIRED: Add peer-reviewed citations on GLONASS FDMA IFB calibration and RTCM 1230 handling before journal submission.]`.

At low geomagnetic latitudes such as Nigeria, ionospheric dynamics represent the primary error source for carrier-phase positioning. The Equatorial Ionisation Anomaly creates steep meridional TEC gradients and post-sunset plasma bubbles that drive rapid phase fluctuations quantified by the Rate of TEC Index (ROTI) (Pi et al., 1997). Prior studies over West Africa have documented pronounced diurnal and seasonal TEC variability across Nigerian stations even under low solar activity (Bolaji et al., 2012). On the neutral-atmosphere side, hydrostatic zenith tropospheric delay (ZHD) is well captured by empirical models such as Saastamoinen and UNB3m paired with Niell mapping functions (Niell, 1996; Leandro et al., 2006), whereas zenith wet delay (ZWD) exhibits high spatio-temporal variability across Nigeria's tropical maritime and dry Sahelian Harmattan zones. External global products such as IONosphere Map EXchange (IONEX) grids (Schaer et al., 1998) and Differential Code Biases (DCBs) support absolute TEC calibration, while offline PPP-AR engines provide independent ZTD benchmarks (Geng et al., 2019).

### 2.4 RTCM Standards, NTRIP Architecture, and Open-Source GNSS Engines

Real-time differential GNSS interoperability rests on RTCM Standard 10403.3 (RTCM Special Committee No. 104, 2016), which defines 24-bit Cyclic Redundancy Check (CRC-24Q) binary framing, stationary antenna reference point messages (1005, 1006), antenna/receiver descriptors (1007, 1008, 1033), GLONASS ephemerides and code-phase biases (1020, 1230), and constellation-specific Multiple Signal Messages (MSM4: 1074 GPS, 1084 GLONASS, 1094 Galileo, 1124 BeiDou). Transport of these streams over TCP/IP networks is standardised by NTRIP Version 2.0 (RTCM Special Committee No. 104, 2011; Weber et al., 2005), which defines three actors: NTRIP Sources (reference stations or correction generators), an NTRIP Caster (HTTP-based stream broker exposing mountpoints and source tables), and NTRIP Clients (rovers or downstream ingestors).

Open-source GNSS software ecosystems provide essential building blocks for reproducible research platforms. RTKLIB (Takasu and Yasuda, 2009) supplies standard single-baseline RTK post-processing (`rnx2rtkp`), RTCM-to-RINEX conversion (`convbin`), stream relaying (`str2str`), and real-time RTK (`rtkrcv`). PRIDE PPP-AR (Geng et al., 2019) provides open-source multi-GNSS PPP with ambiguity resolution suited for independent geodetic coordinate determination in modern International Terrestrial Reference Frame realisations such as ITRF2020/IGS20 (Altamimi et al., 2023). Independent cross-decoding tools such as the ESA/gAGE-UPC GNSS-Lab Tool Suite (gLAB) (ESA / gAGE-UPC) and BKG NTRIP resources (Federal Agency for Cartography and Geodesy) further support protocol auditing.

### 2.5 Nigerian GNSS Infrastructure and Developing-Region Context

Nigeria's NIGNET network was deployed by OSGoF to establish an active permanent geodetic network aligned with AFREF (Jatau et al., 2010; Adebomehin, 2016). Despite its strategic geodetic value, public documentation and archive audits reveal recurring operational challenges typical of developing-region CORS deployments: sparse national station geometry, intermittent power and telecommunications outages, incomplete public metadata logs, and restricted real-time stream access `[EVIDENCE REQUIRED: Conduct and integrate a systematic peer-reviewed literature search on post-2016 NIGNET operational performance and developing-region CORS/NRTK deployments across Sub-Saharan Africa, South America, and Southeast Asia prior to journal submission.]`. Existing open-source tools (such as standalone RTKLIB or BKG casters) solve isolated processing or transport functions, yet they do not provide an integrated, locally adaptable, fail-closed control-and-correction architecture with built-in geodetic provenance auditing, multi-provider admission gating, and reproducible experiment management tailored to sparse equatorial CORS networks. NLGCP was designed to close this architectural gap.

---

## 3. Requirements Analysis and Design Methodology

### 3.1 System Objectives and Nigerian Infrastructure Constraints

NLGCP's engineering scope is formally governed by the project's Technical Baseline v1.0 (`docs/technical-baseline/v1.0/`, 24 baseline documents and `ADR-001` to `ADR-012`). The platform's overarching objective is to ingest multi-provider GNSS observations, preserve immutable geodetic evidence, perform quality control and single-baseline or local-network processing, enforce fail-closed integrity gating, encode and distribute standards-compliant RTCM corrections via NTRIP, and expose a decoupled web/API control plane for monitoring and future user administration.

Five Nigerian infrastructure constraints directly shaped system requirements:

1. **Sparse, Heterogeneous Station Topology:** Inter-station distances in verified archives span 105.6 km to 1,029.0 km (2024) and 188.1 km to 1,218.7 km (2011), requiring regional service cells (`ADR-008`) capable of combining NIGNET national ties with partner or platform-owned densification stations (`ADR-001`).
2. **Unverified Historical Metadata:** Raw RINEX header approximate positions in Nigerian archives deviate from PRIDE PPP-AR reference coordinates by 0.77 m to 5.87 m in 2011 and 5.22 m at `PHRI00NGA` in 2024, necessitating strict coordinate-interval and reference-frame verification prior to admission.
3. **Intermittent Dual-Frequency Availability and Equatorial Disturbances:** Silent receiver faults (such as `RUST` experiencing 0% L2/P2 availability in December 2011) and post-sunset equatorial scintillation require automated fail-closed screening and integrity-first fallback.
4. **Restricted External CORS Access:** Candidate Nigerian providers (`NIGNET_OSGOF`, `SOGPOS_SACREDION`, `CORSLOCATE_NG`) require formal institutional agreements or paid subscriptions, requiring offline archived replay and credential-gated provider admission without unauthorised network probing.
5. **Constrained Pilot Compute and Connectivity:** Single-host Docker Compose deployment (`ADR-010`) is prioritised over premature multi-cluster Kubernetes orchestration to control complexity and operational cost during research validation.

### 3.2 Functional, Non-Functional, Data, and Security Requirements

Baseline Document 02 formalises system requirements under domain-prefixed identifiers (`DOMAIN-REQ-NNN`), each bound to an explicit verification method: Inspection (I), Analysis (A), Laboratory test (L), Replay test (R), or Field test (F). Crucially, the baseline enforces a **pilot-derived parameterisation rule**: numeric thresholds dependent on Nigerian field conditions (maximum single-base distance, regional cell spacing, correction-age limits, residual bounds, ambiguity validation thresholds, acceptable Time to First Fix, and commercial Service Level Objectives) are deliberately deferred rather than hard-coded from temperate-latitude guidelines. Table 1 summarises the core requirements taxonomy and current implementation alignment.

**Table 1.** Summary of NLGCP system requirements domains, governing principles, verification methods, and implementation status (sourced from `docs/technical-baseline/v1.0/docs/02-system-requirements-specification.md` and `tables/table01_system_requirements.csv`).

| Domain | Requirement IDs | Mandatory Architectural Principle | Verification Method | Current Alignment |
|---|---|---|---|---|
| CORS & Ingestion | `ING-REQ-001` to `005` | Persistent authenticated RTCM 3.x ingestion; independent arrival timestamping; station isolation on disconnect | L / R | Partially implemented (Go client & Stage A tested; live external CORS blocked) |
| Offline / Replay Data | `DAT-REQ-001` to `003` | Immutable raw RINEX and navigation archival; mandatory SHA-256, interval, and format metadata | I / L / A | Implemented (B-00 archive & read-only raw mounts) |
| Epoch Alignment & QC | `QC-REQ-001` to `004` | Multi-station epoch synchronisation; gap/malformed detection; exclusion of `UNAVAILABLE` stations | L / R / F | Partially implemented (offline batch QC v1.0 provisional; no live daemon) |
| GNSS Processing | `RTK/NRTK/AMB/ATM-REQ` | Single-base baseline, local network formation, validated integer ambiguities, consistent atmospheric modelling | A / R / F | Implemented (offline single-base) / Experimental (NRTK, IAR, atmosphere) |
| VRS & Hybrid Service | `VRS-REQ-001` to `003`; `HYB-REQ-001` to `002` | Rover-position VRS cell selection; fail-closed downgrade to single-base or declared unavailable mode | L / R / F | Implemented (Phase 8 routing); operational VRS blocked |
| Correction Distribution | `NTRIP-REQ-001` to `004` | Standards-based NTRIP delivery; isolated authentication; HA recovery without scientific reconfiguration | L / F | Partially implemented (`127.0.0.1` loopback only; no TLS or HA) |
| User / Control Platform | `PLAT-REQ-001` to `004` | Control plane strictly adjacent to correction path; operator visibility; future device and RBAC management | L | Partially implemented (read-only Ops Centre; CP-01 static demo; no RBAC) |
| Non-Functional & Security | `NFR-INT/HA/OBS-001` | Integrity overrides nominal uptime; non-Internet-exposed internal ports; distinct web/NTRIP security domains | I / L / F | Partially implemented (`SEC-14` verified lab controls; `SEC-01` to `13` open) |

### 3.3 Evidence-Gated Development Methodology

NLGCP followed an iterative, evidence-gated engineering methodology organised across numbered phases (Phases 0 to 14E completed or partially implemented; Phases 14F, 15, 16, and 17 formally planned/not started) and focused scientific sprints (B-00 through B-09, Integer-Preserving Fixed-VRS, and `NLGCP-E2E-01`). Every subsystem is tracked against a strict seven-level validation hierarchy (`IMPLEMENTED`, `UNIT_TESTED`, `INTEGRATION_TESTED`, `INDEPENDENTLY_VALIDATED`, `SCIENTIFICALLY_VALIDATED`, `HARDWARE_VALIDATED`, `OPERATIONALLY_APPROVED`). Promotion across levels requires verifiable repository artefacts, immutable raw data integrity (`ADR-009`), and independent audit sign-off. Synthetic fixtures are programmatically stamped `SYNTHETIC TEST DATA - NOT VALID FOR SCIENTIFIC RESULTS` and blocked from authentic experimental pipelines. Architectural deviations require explicit Architecture Decision Records; where historical phases produced superseded outputs (such as Phase 6 pre-review `geometry-v1`/`v2`), original records were preserved and formally superseded rather than erased.

---

## 4. NLGCP System Architecture

### 4.1 Four-Plane Separation and Core Invariant

To reconcile scientific reproducibility, real-time streaming resilience, and safe operational governance, NLGCP implements a **four-plane architecture** (`docs/project/SYSTEM_ARCHITECTURE.md`), illustrated in Figure 1:

1. **Plane 1: Immutable Data and Provenance Plane (`ADR-009`):** An external read-only storage vault (`${NLGCP_DATA_ROOT}`) houses raw RINEX archives, navigation products, and precise orbits outside Git version control, paired with the in-repository B-00 machine-readable provenance archive (`research/archive/` and `research/research_archive/`).
2. **Plane 2: Offline Scientific Research and Validation Plane:** Fourteen modular Python packages under `research/` perform observation quality control, single-baseline RTK, offline NRTK, equatorial atmospheric modelling, offline Network IAR, experimental VRS synthesis, and hybrid correction decisioning, invoking strictly unmodified pinned external binaries (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB 6.0.0`, and `CRX2RNX ver.4.2.0`).
3. **Plane 3: Correction Ingestion, Encoding, and Loopback Distribution Plane:** Encompasses the Go NTRIP ingestion service (`services/gnss-ingestor`), Python RTCM framing/replay (`research/rtcm_replay`), Python NTRIP ingestion (`research/ntrip_ingestion`), bit-level RTCM 3.2 encoders and clean-room decoders (`research/rtcm_generation`), and the Python correction runtime (`services/correction-service`) hosting the loopback NTRIP v2.0/v1.0 caster, client, Phase 8 to Phase 11 runtime decision bridge, and Phase 14B to 14E replay/processing orchestrators. Two planned native/monitoring services (`services/nrtk-engine` in C/C++ and `services/station-monitor`) reside in this plane as Phase 1 stubs.
4. **Plane 4: Read-Only Control and Monitoring Plane (`ADR-007`):** Consists of the containerised FastAPI service (`apps/api`), the Next.js frontend (`apps/web`), and single-host Docker Compose infrastructure (`postgis/postgis:17-3.5`, `nats:2.11-alpine`, `redis:8-alpine`), with every host port bound exclusively to `127.0.0.1`.

The primary architectural invariant (`ADR-007`) stipulates that the web and API control plane sits adjacent to, and never inline with, the correction processing and NTRIP delivery path. A failure in `apps/api` or `apps/web` cannot interrupt active correction streams on `services/correction-service`.

![Figure 1: Overall NLGCP four-plane system architecture distinguishing implemented, empirically validated, partial/stub, and blocked/planned subsystems.](figures/fig01_overall_nlgcp_architecture.png)

### 4.2 End-to-End Processing Pipeline and Subsystem Interactions

Figure 2 traces the end-to-end observation ingestion, preprocessing, quality control, positioning, hybrid decisioning, and RTCM generation workflow across Planes 1 through 3. Raw archived RINEX 2.11 or Hatanaka-compressed (`*.24D.Z`) files are staged read-only into derived working directories (`CRX2RNX ver.4.2.0`) and screened by the Phase 4 Quality Control engine (`nlgcp_gnss_qc`) against versioned profile definitions (`qc-profiles-v1.0.json`). Sessions failing dual-frequency completeness or coordinate-provenance checks are rejected fail-closed before reaching processing modules.

Eligible single-base or multi-station sessions enter either the single-baseline RTK pathway (pinned `RTKLIB rnx2rtkp`) or the offline network/atmospheric/VRS research modules. Downstream, the Phase 8 Hybrid Correction Decision Engine (`nlgcp_hybrid_decision`, policy `v1.0`) evaluates network geometry, atmospheric validation status, and station health before emitting a cryptographically fingerprinted routing decision (`VRS`, `SINGLE_BASE`, or `NO_CORRECTION`). The B-08 runtime bridge (`decision_bridge.py`) enforces this decision before allowing RTCM frame encoding, guaranteeing that unvalidated operational VRS requests are rejected fail-closed (`VRS_ONLY -> NO_CORRECTION / BLOCKED`, `AUTO -> SINGLE_BASE`).

![Figure 2: NLGCP end-to-end GNSS observation ingestion, quality control, processing, hybrid decisioning, and validation pipeline.](figures/fig02_gnss_ingestion_and_processing_pipeline.png)

### 4.3 Event Messaging, Database, and RTCM/NTRIP Delivery Architecture

Component interactions between Plane 3 and Plane 4 are defined by versioned immutable event contracts (`nlgcp.events.v1`, implemented in `services/correction-service/src/nlgcp_correction_service/events.py`). Every `EventEnvelope` enforces subject-grammar validation (`correction.replay.<STATION>`, `correction.live.<STATION>`) and programmatically rejects `operational_approved = True`. While `compose.yml` provisions `nats:2.11-alpine` with JetStream enabled and `events.py` defines `NatsJetStreamConfig`, the current Python runtime dispatches events through an in-process `BoundedEventBus` rather than live NATS JetStream streaming.

Figure 3 depicts the RTCM 3.2 encoding, independent decoding, and loopback NTRIP delivery architecture. The `MessageFamilyRegistry` tracks per-message readiness statuses explicitly. Encoded RTCM payloads are framed using Phase 9 CRC-24Q (`nlgcp_rtcm_replay.framing`) and verified atomically prior to publication into `MountpointBroker`, which maintains strict mountpoint isolation between synthetic fixtures (`/NLGCP_TEST`, `synthetic_only=True`) and authentic research streams (`/NLGCP_VRS_EXP`, `experimental_vrs_only=True`).

![Figure 3: NLGCP RTCM 3.2 correction generation, multi-decoder auditing, and loopback NTRIP delivery architecture.](figures/fig03_rtcm_ntrip_delivery_architecture.png)

### 4.4 Technology Stack Inventory

Table 2 details the verified technologies, pinned versions, cryptographic provenance, and runtime roles implemented in the repository.

**Table 2.** Verified NLGCP software technology stack, pinned provenance, and runtime roles (sourced from `software_inventory.json`, `compose.yml`, `pyproject.toml`, `apps/web/package.json`, `services/gnss-ingestor/go.mod`, and `tables/table02_technology_stack.csv`).

| Layer | Technology & Verified Version | Pinned Provenance / Container Base | Architectural Role |
|---|---|---|---|
| GNSS Positioning & RTCM Core | RTKLIB `v2.4.2-p13` (unmodified) | Commit `71db0ffa`; `rnx2rtkp` `b4a96cd0`; `convbin` `b575f81e`; `str2str` `fe60cfee`; `rtkrcv` `2b1f2e52` | Offline RTK positioning, RTCM-to-RINEX reconstruction, loopback relay, live smoke test |
| Offline Geodetic Truth | PRIDE PPP-AR `3.2.8` (unmodified) | Commit `4907bfe5`; `pdp3` `9e526f55` (`178,876 B`) | Independent station coordinate and ZTD reference truth (`ADR-003`) |
| Independent Non-RTKLIB Decoders | ESA gLAB `6.0.0`; `pyrtcm 1.2.1`; clean-room `spec_decoder.py` | `gLAB_linux` `ca530155`; `input.c` `16fd82ea` | Cross-vendor RTCM 3.2 CRC-24Q and semantic protocol verification |
| RINEX Decompression | `CRX2RNX ver.4.2.0` | SHA-256 `450dc590` | Read-only staging of Hatanaka `*.24D.Z` archives |
| Research Packages & Control API | Python `3.12.3`, FastAPI `0.141.1`, NumPy `2.5.3`, Pydantic Settings, Uvicorn, Alembic | `python:3.12-slim` (`USER 65532:65532`) | 14 research packages, `correction-service`, and 15 read-only `/api/v1` GET routes |
| Persistent CORS Ingestor | Go `1.24` (`go.mod`; tested `go1.25.6`, zero external deps) | `golang:1.24-alpine` to `alpine:3.22` (`USER nlgcp`) | 13 NTRIP v2/v1 client modules and `SEC-05` HTTP health boundary |
| Native NRTK Stub | C17 / C++20, CMake `3.28.3`, `gcc`/`g++ 13.3.0` | `services/nrtk-engine/CMakeLists.txt` | Phase 1 `--health`/`--version` scaffold only |
| Frontend Applications | Next.js `16.3.2`, React `19.2.8`, TypeScript `6.0.3`, Vitest `3.2.7` | `node:20-alpine` (`USER node`) | Mission Control 2.0 Ops Centre (8 nav routes) and CP-01 Customer Portal prototype (11 demo routes) |
| Data Store, Broker & Cache | `postgis/postgis:17-3.5`, `nats:2.11-alpine`, `redis:8-alpine` | `compose.yml` (`127.0.0.1` host bindings) | 12 domain tables & 13 SQL `CHECK` constraints; JetStream broker; Redis provisioned but unused |

---

## 5. System Implementation

To prevent conflating compiled scaffolds or offline research prototypes with operational services, each implemented component is described alongside its verified maturity level (`IMPLEMENTED`, `PARTIALLY IMPLEMENTED`, `EXPERIMENTAL`, `CONCEPTUAL`, `PLANNED`, or `NOT IMPLEMENTED`).

### 5.1 RINEX Ingestion, Observation Preprocessing, and Quality Control

**Status:** `PARTIALLY IMPLEMENTED` (offline batch processing complete; native RINEX 3.04 observation ingestion planned; live CORS ingestion blocked).

Offline observation ingestion handles RINEX 2.11 observation files (both uncompressed and Hatanaka-compressed `*.24D.Z` staged via `nlgcp_single_base.conversion.convert_observation` invoking `CRX2RNX ver.4.2.0`), RINEX 2.10 GPS/GLONASS navigation files (`.11n.Z`, `.11g.Z`), merged RINEX 3.04 multi-GNSS broadcast navigation (`BRDC00IGS_R_*_MN.rnx.gz`), and reconstructed RINEX 3.02 observation files produced by `convbin`. Read-only raw archive invariants (`ADR-009`) are programmatically enforced by `_assert_safe_output_dir` in `gnss_processing.py`, blocking any write into raw or incoming vault paths.

Observation quality control is implemented in `research/gnss_qc/` (`nlgcp_gnss_qc`, 8 modules) using versioned profiles (`qc-profiles-v1.0.json`) evaluating three admission targets: `archive`, `single_base_rtk`, and `network_rtk`. On the canonical 2024 Nigerian archive (1,290 station-days across 8 stations, `3,870` profile evaluations), the engine completed with zero unexpected runtime failures, isolating `DOY 026` as the sole four-station `network_rtk` `ACCEPT` overlap and rejecting degraded sessions including the silent December 2011 `RUST` dual-frequency (`L2=0%`, `P2=0%`) hardware outage. However, Phase 4 QC thresholds remain explicitly `PROVISIONAL` pending Nigerian field calibration, multipath/carrier-to-noise (`C/N0`)/residual rejection gates are absent in `v1.0`, and real-time per-epoch streaming QC (`services/station-monitor/`) remains an unimplemented `README.md` stub.

### 5.2 Integration of Pinned RTKLIB and PRIDE PPP-AR Engines

**Status:** `IMPLEMENTED` (offline and loopback workflows; parallel modern RTKLIB engine `PLANNED` under proposed `ADR-013`).

NLGCP integrates unmodified `RTKLIB v2.4.2-p13` (pinned at Git commit `71db0ffa0d9735697c6adfd06fdf766d0e5ce807`) through Python subprocess wrappers (`research/single_base_rtk/src/nlgcp_single_base/rtklib.py`, `services/correction-service/.../{rtcm_positioning_validation,realtime_streaming,phase14e_validation}.py`) that validate binary SHA-256 digests prior to execution, complemented by three read-only C adapters compiled against upstream headers (`geometry.c`, `rtklib_rtcm_decode.c`, `reference.c`). Similarly, unmodified `PRIDE PPP-AR 3.2.8` (`4907bfe5`) is orchestrated via `coordinates_derive.py` and `scripts/run_b04_pride_ppp.py` to generate independent reference coordinates and ZTD truth in `IGS05`, `IGS08`, and `IGS20` without mixing reference frames silently (`ADR-003`).

Preserving unmodified upstream binaries uncovered four critical legacy RTKLIB `v2.4.2-p13` behaviours that shaped NLGCP's software design: (1) `src/rtkpos.c:883-1110` (`zdres()`) unconditionally subtracts hydrostatic Saastamoinen delay regardless of `pos1-tropopt`; (2) `src/rtkpos.c:507` scales `est-stec` ionospheric state variance proportionally to baseline length (`bl / 1e4`), clamping STEC to zero on sub-metre virtual baselines; (3) `src/rinex.c:730` combined with `src/rtklib.h:486-487` (`NFREQ=3`, `NEXOBS=0`) lacks bounds checking on 14-observable RINEX 2.11 files containing Galileo bands 6, 7, and 8 (`C6/L6/C7/L7/C8/L8`), overwriting `obs->P[0]` with `obs->L[3]` and causing 10,595 km positioning divergence; and (4) `MAXPRNGAL = 30` drops Galileo satellites `E31`, `E33`, `E34`, and `E36`, while Partial Ambiguity Resolution (PAR) and RTCM `1230` decoding are absent and `rtkrcv` `adjweek()` (`rtcm3.c:117`) stamps historical replay times into the host CPU week. NLGCP mitigated the `rinex.c:730` overflow non-destructively via `_stage_rnx211_without_band678()` in `phase14e_validation.py`, stripping bands 6, 7, and 8 solely in derived staging copies while leaving raw archives and binaries untouched.

### 5.3 Single-Baseline RTK, Offline Network RTK, Atmospheric Modelling, and VRS Tiers

**Status:** Single-Baseline RTK `IMPLEMENTED` (offline); Offline Network IAR, Fixed-VRS, and Atmospheric Modelling `EXPERIMENTAL` (operational defaults locked fail-closed); C++ `services/nrtk-engine` `NOT IMPLEMENTED` (Phase 1 stub); FKP and MAC `CONCEPTUAL`.

Single-baseline RTK (`research/single_base_rtk/`, `rtcm_positioning_validation.py`, `phase14e_validation.py`) implements deterministic execution of both conventional `standard_brdc_saas` (`ionoopt=brdc`, `tropopt=saas`, `arthres=3.0`) and long-baseline `long_baseline_est_stec` (`ionoopt=est-stec`, `tropopt=est-ztd`, `arthres=5.0`) strategies, paired with WGS84 Earth-Centred Earth-Fixed (ECEF) to local East-North-Up (ENU) evaluation and the blind `FalseFixGuard` (`research/vrs_generator/src/nlgcp_vrs/network_iar.py`).

Network RTK and VRS research functionality is strictly segregated into three non-overlapping Python tiers to prevent experimental code from contaminating operational routing:

1. **Operational Geometry-Only VRS (`research/vrs_generator/src/nlgcp_vrs/pipeline.py`):** Reviewed `geometry-v3` diagnostic generator locked to `VRS_GEOMETRY_ONLY` (`BEST = ZERO`). Operational VRS delivery is blocked by Phase 8 policy and PostgreSQL `CHECK` constraints.
2. **Experimental Float VRS (`experimental_vrs.py`):** Applies spatially interpolated ionospheric (`idw2`, `ipp_idw2`, `planar`) and tropospheric (`UNB3m`, `network_ztd`) corrections under an `ANCHOR_RELATIVE_FLOAT` policy using an autonomous epoch-0 SPP virtual position to guarantee zero rover-truth leakage.
3. **Experimental Integer-Preserving Fixed-VRS (`fixed_vrs.py`, `nlgcp-fixed-vrs-v1.0`):** Combines reference-only Melbourne-Wübbena wide-lane and two-ZWD ionosphere-free narrow-lane Network IAR (`solve_if_narrowlane_two_zwd()` in `network_iar.py`) with triangle loop-closure verification ($N_{AB} + N_{BC} - N_{AC} = 0$) and code-free fixed atmospheric decomposition.

Atmospheric modelling (`research/atmospheric_spatial_model/`, 22 modules) implements dual-frequency geometry-free ionospheric STEC/VTEC extraction, Single-Layer Model Ionospheric Pierce Point (SLM-IPP) projection, 5-minute ROTI (`Pi et al., 1997`), UNB3m and Saastamoinen/Niell troposphere models, stratified Leave-One-Out Cross-Validation (LOOCV), and Milestone B-05 strictly causal epoch-by-epoch filters (`causal_iono.py` with CODE DCB/IONEX calibration; `causal_tropo.py`). Because sparse 2024 four-station perimeter extrapolation remained `ZERO`-dominated in reviewed LOOCV, NLGCP preserves operational Phase 6 `BEST = ZERO` fail-closed (`ADR-011`). By contrast, the planned real-time C/C++ network solver (`services/nrtk-engine/`, C17/C++20) contains only `--health` and `--version` boilerplate, and FKP/MAC encoders are absent.

### 5.4 Multi-GNSS Processing, RTCM 3.2 Generation, and Loopback NTRIP

**Status:** Multi-GNSS `PARTIALLY IMPLEMENTED` (`G`, `G+R`, `G+E`, `G+R+E` empirically tested; BeiDou `NOT IMPLEMENTED`); RTCM Generation `PARTIALLY IMPLEMENTED` (research/lab validated; registry capped at `SYNTHETICALLY_VALIDATED`); NTRIP Caster/Client `PARTIALLY IMPLEMENTED` (`127.0.0.1` loopback only).

`research/rtcm_generation/` (16 Python modules and 2 native C cross-decoder adapters) implements bit-level RTCM 3.2 encoders with Phase 9 CRC-24Q framing for eleven message types: `1005`, `1006`, `1007`, `1008`, `1020`, `1033`, `1074`, `1084`, `1094`, `1230`, and lab-only `4095`. BeiDou MSM4 (`1124`) is explicitly `DECLARED` (`encoder_key = None`) and rejected fail-closed because zero BeiDou observations exist in any inspected 2011 or 2024 Nigerian archive. A clean-room standalone decoder (`spec_decoder.py`) sharing zero code with the encoders or Phase 9 CRC verifies all ten standard implemented message types independently of RTKLIB. In Phase 14E, `multignss_rtcm.py` integrated authentic RINEX encoding for `1005`/`1006` (emitting `1006` only when verified `0.1710 m` antenna height is present), `1020` (extracting authentic GLONASS FCNs `-7` to `+6` to resolve FDMA carrier-phase wavelengths), `1074`, `1084`, and `1094` (E1 `1C` + E5a `5Q` / E5b `7Q`), while honestly omitting `1230` (`OMITTED_UNVALIDATED_IN_RINEX211_ARCHIVE`).

`services/correction-service/` (19 Python modules, currently uncontainerised) provides `LocalNtripCaster` and `LocalNtripClient` supporting NTRIP v2.0 and v1.0, constant-time `hmac.compare_digest` HTTP Basic authentication across all configured accounts, bounded per-client FIFO queues (`max_queue_frames` up to `4,096`), bounded exponential-backoff reconnection (`ReconnectPolicy`), five-dimension health diagnostics, and controlled historical replay (`historical_replay.py`, `realtime_streaming.py`). Both caster and client programmatically reject any host other than exact `"127.0.0.1"`. On the ingestion side, `services/gnss-ingestor/` implements 13 zero-dependency Go NTRIP client packages and a `SEC-05`-hardened HTTP health server, though live stream orchestration and NATS publication remain unwired in `cmd/ingestor/main.go`, and live external Nigerian CORS access (`research/ntrip_ingestion/.../providers.py`) fails closed as `BLOCKED_EXTERNAL_ACCESS`.

### 5.5 Control-Plane API, PostgreSQL Schema, Mission Control 2.0, and Reproducibility Archive

**Status:** Control-Plane API, PostgreSQL, and Frontend `PARTIALLY IMPLEMENTED`; B-00 Research Archive `IMPLEMENTED`.

- **Backend API (`apps/api/`):** Containerised FastAPI service (`USER 65532:65532`) exposing exactly 15 strictly read-only `GET` endpoints (`/health` plus 14 `/api/v1/*` routes covering health summary, stations, correction engine status, RTCM stats, caster status/clients/mountpoints, diagnostics/errors, scientific readiness, replay status, GNSS processing status, and Phase 14E ROTI/DOP validation status). All write methods return HTTP `405`, CORS is locked to loopback `GET`, and zero secrets or absolute host paths are leaked. However, API authentication and Role-Based Access Control (RBAC) are absent (`SEC-02`), and `/api/v1/stations` currently reads verified CSV catalogues (`b04_station_coordinate_catalogue.csv` and `igs20_2024_station_coordinate_catalogue.csv`) rather than executing live PostgreSQL queries.
- **Database Infrastructure (`database/`):** `postgis/postgis:17-3.5` managed via four Alembic migrations (head `9c4a7e2f1b08`) creating 12 explicit domain/migration tables (`schema_migrations`, `metadata_sources`, `providers`, `stations`, `station_coordinates`, `station_equipment`, `cors_providers`, `ntrip_mountpoints`, `correction_decisions`, `rtcm_generation_runs`, `ingestion_sessions`, `control_plane_audit_events`; 16 tables total including Alembic and PostGIS system metadata) and 13 SQL `CHECK` constraints, including two hard database-level operational-promotion blocks (`operational_approved = false` and `classification <> 'OPERATIONAL_APPROVED'`). Although `001_enable_postgis.sql` activates the PostGIS extension, **zero PostGIS `geometry` or `geography` columns exist in any migration**, with coordinates currently stored as SQL `NUMERIC` fields.
- **Mission Control 2.0 and CP-01 Customer Portal (`apps/web/`):** Path-aware shell isolation (`AppChrome.tsx`) cleanly separates two Next.js 16 frontends: (1) **Mission Control 2.0**, an 8-section read-only engineering dashboard (`/`, `/dashboard/{stations,network,corrections,rtcm,ntrip,diagnostics,administration}`) consuming 13 parallel read-only API endpoints, displaying seven mandatory safety annunciator labels verbatim (including `OPERATIONAL APPROVAL: FORBIDDEN`), and rendering station topology via a static `SvgNigeriaMapRenderer.tsx` (rather than Baseline `MapLibre GL`; `/api/v1/validation/phase14e/status` is not yet wired to a UI panel); and (2) **CP-01 Customer Portal**, an 11-route scoped monochrome prototype (`/portal/*`, `/login`, `/register`, `/forgot-password`) backed exclusively by client-side typed demo fixtures (`PortalDemoProvider.tsx`) with zero backend, authentication, payment, or NTRIP provisioning.
- **Experiment Management and Cryptographic Provenance Archive (`research/research_archive/`, `research/archive/`):** Implements six JSON Schema Draft 2020-12 definitions validating 21 datasets, 17 registered B-00 experiments, 24 artefacts (plus 311 nested B-02 outputs), 8 software entries, 18 findings, 12 limitations, 14 claims, 14 security findings, and 6 reproducibility records, verified read-only via the `nlgcp archive verify --verify-nested` CLI.

### 5.6 Implementation Maturity Matrix

Figure 4 and Table 3 consolidate subsystem maturity across all platform domains, making explicit where components are implemented, partially implemented, experimental, conceptual, planned, or unimplemented.

![Figure 4: Summary of NLGCP subsystem implementation maturity across 18 architectural domains and security register posture (SEC-01 to SEC-14).](figures/fig04_implementation_maturity_and_interaction.png)

**Table 3.** Master NLGCP component implementation status matrix as of 8 December 2026 (sourced from `implementation_status_matrix.md` and `tables/table04_implementation_status_matrix.csv`).

| Subsystem / Domain | Maturity Classification | Primary Repository Location | Verified Scope & Mandatory Limitations |
|---|---|---|---|
| B-00 Research Archive & Provenance | **IMPLEMENTED** | `research/research_archive/`, `research/archive/` | 6 JSON schemas; `nlgcp archive verify --verify-nested` exit `0`; early CLI shell provenance partial (`15/17`) |
| Single-Baseline RTK (Offline) | **IMPLEMENTED** | `research/single_base_rtk/`, `phase14e_validation.py` | Pinned `RTKLIB v2.4.2-p13` + `FalseFixGuard`; `<50 km` Nigerian dataset pending Phase 14F |
| PRIDE PPP-AR Truth Pipeline | **IMPLEMENTED** | `research/single_base_rtk/`, `scripts/run_b04_pride_ppp.py` | Verified 13 Nigerian stations; 219/220 2024 days pending MGEX precise products |
| Hybrid Decision Engine (Phase 8) | **IMPLEMENTED** | `research/hybrid_decision_engine/`, `decision_bridge.py` | Fail-closed `AUTO -> SINGLE_BASE`, `VRS_ONLY -> BLOCKED`; policy `v1.0` provisional |
| GNSS Quality Control (`v1.0`) | **PARTIALLY IMPLEMENTED** | `research/gnss_qc/` | Offline batch validated on 1,290 sessions; provisional thresholds; no multipath/C/N0; no live daemon |
| RINEX & Navigation Preprocessing | **PARTIALLY IMPLEMENTED** | `nlgcp_single_base/conversion.py`, `multignss_rtcm.py` | RINEX 2.11 + Hatanaka `*.24D.Z` + RINEX 2.10/3.04 nav working; native RINEX 3.04 obs planned |
| Multi-GNSS Integration (`G/R/E/C`) | **PARTIALLY IMPLEMENTED** | `multignss_rtcm.py`, `phase14e_validation.py` | `G`, `G+R`, `G+E`, `G+R+E` validated; `MAXPRNGAL=30`, no PAR, `1230` omitted; BeiDou `NOT IMPLEMENTED` |
| RTCM 3.2 Generation & Decoding | **PARTIALLY IMPLEMENTED** | `research/rtcm_generation/`, `multignss_rtcm.py` | `1005/06/20/74/84/94` authentic; `1007/08/33/1230/4095` synthetic; `1124` declared; no HW decode |
| NTRIP Caster & Client | **PARTIALLY IMPLEMENTED** | `services/correction-service/` | Byte-exact `127.0.0.1` loopback (`NLGCP_TEST`, `NLGCP_VRS_EXP`); no TLS (`SEC-01`), no GGA, uncontainerised (`SEC-10`) |
| Go `gnss-ingestor` | **PARTIALLY IMPLEMENTED** | `services/gnss-ingestor/` | 13 NTRIP modules + `SEC-05` HTTP server tested; live NATS publishing unwired; external CORS blocked |
| PostgreSQL / PostGIS Store | **PARTIALLY IMPLEMENTED** | `database/alembic/versions/` | 12 domain tables + 13 SQL `CHECK`s verified; **0 PostGIS spatial columns**; API reads CSVs; `CHANGE_ME` open |
| FastAPI Control Plane | **PARTIALLY IMPLEMENTED** | `apps/api/src/nlgcp_api/` | 15 read-only GET routes (`POST -> 405`), loopback CORS; **no auth/RBAC (`SEC-02`)** |
| Messaging & Cache (NATS / Redis) | **PARTIALLY IMPLEMENTED** | `events.py`, `compose.yml` | In-process `BoundedEventBus` active; live NATS streaming unwired (`BE-02`); **Redis has 0 consumers** |
| Frontend (Mission Control & CP-01) | **PARTIALLY IMPLEMENTED** | `apps/web/` | Ops Centre read-only & Chromium-verified (SVG map, no MapLibre); **CP-01 static local demo only** |
| Offline Network IAR & Fixed-VRS | **EXPERIMENTAL** | `research/vrs_generator/.../{network_iar,fixed_vrs}.py` | Offline Python only (`583/583` N1 closures, cm VRS FIX); operational VRS strictly `BLOCKED` |
| Atmospheric Modelling | **EXPERIMENTAL** | `research/atmospheric_spatial_model/` | Offline & B-05 causal filters validated; operational default locked to **`BEST = ZERO`** |
| C++ `nrtk-engine` & `station-monitor` | **NOT IMPLEMENTED (STUB)** | `services/nrtk-engine/`, `services/station-monitor/` | Phase 1 `--health` stub and empty `README.md` stub only |
| FKP & MAC NRTK Concepts | **CONCEPTUAL** | `docs/research/integer_preserving_fixed_vrs_synthesis.md` | Zero code or RTCM 1014 to 1017 / 1034 to 1035 encoders |
| Non-Loopback Security & Field Ops | **PLANNED / BLOCKED** | `security_findings_register.json`, `phase14f-*/` | `SEC-01` to `13` formally `OPEN`; `SEC-14` verified lab control; `BLOCKED_EXTERNAL_ACCESS`; `BLOCKED_HARDWARE_ACCESS` |

---

## 6. Engineering Decisions and Design Trade-offs

NLGCP's core architectural choices are codified in twelve accepted Architecture Decision Records (`ADR-001` to `ADR-012`), five documented post-baseline decisions, and one proposed future record (`ADR-013`), summarised in Table 4.

**Table 4.** Summary of NLGCP architectural decisions, documented justifications, and compliance status (sourced from `docs/technical-baseline/v1.0/adr/ADR-001..012.md`, `engineering_decisions.md`, and `tables/table03_engineering_decisions.csv`).

| Decision ID | Architectural Choice | Documented Rationale | Trade-Off & Current Compliance |
|---|---|---|---|
| `ADR-001` | Source-independent CORS ingestion | Prevents lock-in to one provider; enables partner densification around NIGNET | Active in Go/Python schemas; external access remains legally/operationally blocked |
| `ADR-002` | Unmodified RTKLIB as primary GNSS core | Reuses validated RTK/RTCM mechanics rather than re-inventing baseline geodesy | Preserves auditability, but pins legacy `v2.4.2-p13` limits (`MAXPRNGAL=30`, no PAR, `rinex.c:730`) |
| `ADR-003` | PRIDE PPP-AR for offline truth & coordinates | Independent mm-level station truth and ZTD separated from live NRTK path | Verified 13 stations; depends on external MGEX precise orbits/clocks/biases |
| `ADR-004` | Go for persistent CORS stream ingestion | Lightweight concurrency and static binaries suit I/O-bound long-lived streams | 13 NTRIP modules tested; live daemon orchestration deferred |
| `ADR-005` | NATS JetStream over Apache Kafka | Low-latency pub/sub and bounded replay without Kafka's JVM/operational weight | Contracts and Compose verified, but runtime uses in-process `BoundedEventBus` |
| `ADR-006` | PostgreSQL + PostGIS unified metadata store | Co-locates relational provenance and spatial routing while excluding raw obs | 12 tables and 13 `CHECK`s active; spatial column migration deferred |
| `ADR-007` | Decoupled web control and correction planes | Ensures web/API failures never interrupt valid correction delivery | Enforced across `apps/` vs. `services/` and verified in `NLGCP-E2E-01` |
| `ADR-008` | Localised regional service cells | Sparse national layout and equatorial gradients invalidate monolithic models | Supported by interior vs. perimeter LOOCV; live cell commissioning planned |
| `ADR-009` | Immutable external raw GNSS archive | Guarantees exact replayability and prevents accidental mutation of raw data | Enforced via read-only mounts and SHA-256 verification CLI |
| `ADR-010` | Docker Compose for pilot; defer Kubernetes | Avoids premature cluster complexity during research and pilot phases | Single-host Compose active; zero Kubernetes manifests |
| `ADR-011` | Fail closed on correction integrity | Misleading high-precision status is more harmful than declared unavailability | Enforced in QC, Phase 6 `BEST=ZERO`, `FalseFixGuard`, DB `CHECK`s, and UI |
| `ADR-012` | Hybrid VRS primary with single-base fallback | Supports NRTK research while ensuring resilient single-base service | Enforced in Phase 8 routing (`AUTO -> SINGLE_BASE`, `VRS_ONLY -> BLOCKED`) |
| `ADR-013` *(Proposed)* | Parallel modern RTKLIB (`demo5`/`v2.4.3-b34`) | Evaluates `MAXPRNGAL>=36`, PAR, native RINEX 3.04, and RTCM `1230` alongside `v2.4.2-p13` | `PLANNED / NOT APPROVED` (Phase 14F Gate 1) |

### 6.1 Key Design Trade-Offs Observed During Implementation

Four structural engineering trade-offs emerged directly from empirical implementation:

1. **Pinning Legacy Unmodified `RTKLIB v2.4.2-p13` vs. Modern Multi-GNSS Capability:** Maintaining bit-exact continuity with Phase 3 through Phase 14D baselines prevented silent solver drift, yet imposed hard scientific constraints on Galileo (`MAXPRNGAL=30`, `rinex.c:730` overflow), multi-GNSS ambiguity resolution (absent PAR), and GLONASS code-phase bias handling (`1230`). Proposed `ADR-013` resolves this trade-off through *parallel* benchmarking rather than silent binary replacement.
2. **Integrity-First Fail-Closed Gating vs. Nominal Availability:** Enforcing `BEST = ZERO`, `VRS_GEOMETRY_ONLY`, convex-hull containment (`require_interior_hull=True`), and blind `FalseFixGuard` gating eliminated false-fix escapes across offline evaluations at the deliberate cost of keeping operational VRS unavailable and capping offline Fixed-VRS availability at 0.5% to 7.4% over 200 km to 520 km Nigerian spacing.
3. **Research Isolation vs. Production Runtime Integration:** Building custom Python encoders (`research/rtcm_generation`), a loopback TCP caster (`services/correction-service`), CSV-backed API endpoints, and an in-process `BoundedEventBus` enabled rapid deterministic fault injection and strict synthetic-vs-authentic isolation, but created integration debt (`BE-02`, uncontainerised `correction-service`, unwired PostGIS spatial queries, and unimplemented C++ `nrtk-engine`).
4. **Loopback Laboratory Security vs. Network Exposure:** Enforcing `127.0.0.1`-only binding and constant-time credential checking (`SEC-14 = VERIFIED_LAB_CONTROL`) allows safe local evaluation, while intentionally blocking campus-network or public deployment until Phase 15 closes all non-loopback security findings (`SEC-01` to `SEC-13`).

### 6.2 Undocumented Architectural Decisions Requiring Author Confirmation

A rigorous audit of the repository identified eight implemented choices whose original engineering justification is undocumented or diverges from Baseline v1.0 without a superseding ADR. Rather than fabricating post-hoc rationales, these items are flagged explicitly for author resolution prior to journal submission (detailed in `author_queries.md`):

- `[AUTHOR CONFIRMATION REQUIRED: CONF-01: Confirm the original Phase 1 rationale for pinning RTKLIB v2.4.2-p13 rather than v2.4.3-b34 or rtklibexplorer demo5.]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-02: Baseline Doc 09 Section 7 cautions against custom NTRIP protocols due to interoperability risk; confirm the engineering rationale for implementing custom Python RTCM 3.2 encoders and a custom Python TCP LocalNtripCaster rather than wrapping RTKLIB strsvr or BKG BNC.]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-03: Confirm why compose.yml deploys postgis/postgis:17-3.5 instead of the PostgreSQL 18 baseline specified in Baseline Doc 09.]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-04: Confirm why station coordinates in migration 45cf4a80f5ae were implemented as SQL NUMERIC columns rather than PostGIS geometry/geography columns despite enabling the PostGIS extension.]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-05: Confirm why S3-compatible/MinIO object storage specified in Baseline Doc 09 was omitted from compose.yml in favour of bind-mounted local storage (${NLGCP_DATA_ROOT}).]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-06: Confirm whether redis:8-alpine in compose.yml is intentionally retained as a Phase 1 placeholder for future Phase 15 session and rate-limit caching (SEC-03).]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-07: Confirm whether the custom static SvgNigeriaMapRenderer.tsx in Mission Control 2.0 was deliberately chosen over Baseline MapLibre GL to keep the offline laboratory dashboard air-gapped and dependency-free.]`
- `[AUTHOR CONFIRMATION REQUIRED: CONF-08: Confirm the comparative selection criteria justifying FastAPI + Pydantic and Next.js 16 + React 19 + TypeScript 6 over alternative control-plane stacks.]`

---

## 7. System Verification and Implementation Assessment

In accordance with NLGCP's scientific-integrity governance, **software verification** (confirming that code compiles, satisfies type contracts, passes unit/integration tests, and upholds safety invariants) is strictly separated from **scientific positioning validation** (reported in companion `Publication 2`) and **operational field validation** (not yet performed).

### 7.1 Automated Software Quality Assurance and Static Verification

Across the repository's 461 code files (356 non-test source files and 105 automated test files spanning Python, TypeScript/React, Go, C/C++, SQL, and CSS), automated verification gates recorded on commit `ba2f3e8` / `d1eef15` (`EVIDENCE_INDEX.md`) confirm consistent engineering integrity across all active languages (Table 5).

**Table 5.** Summary of NLGCP automated software verification, integrated loopback testing, and cryptographic archive assurance (sourced from `EVIDENCE_INDEX.md`, `CURRENT_WORK.md`, and `tables/table05_verification_evidence.csv`).

| Verification Layer | Tool / Test Suite | Observed Result | Scope & Integrity Boundary |
|---|---|---|---|
| Python Lint & Strict Typing | `ruff check .` & `mypy --strict` (`307` files) | `0` lint issues; `0` strict type errors | Software static assurance only |
| Python Automated Suite | `pytest` with `RTKLIB_SOURCE` | `945 passed, 0 failed, 0 skipped` (`284.88 s`) | Combines labelled synthetic unit/fault tests and archived-data tests |
| Go Ingestor Assurance | `gofmt`, `go vet`, `go test ./...` | `30+` tests PASS (incl. `SEC-05` HTTP timeout test) | Local loopback / unit verification only |
| Frontend Assurance | `eslint`, `tsc --noEmit`, `vitest`, `next build`, Chromium QA | `0` warnings; `66/66` Vitest; `22/22` routes built; Ops Chromium QA PASS across `4` viewports (`1440` to `390 px`) | CP-01 Customer Portal browser visual QA not performed; CP-01 is static demo state |
| Native Engine Stub | `cmake` + `ctest` (`services/nrtk-engine`) | `1/1` CTest PASS (`--health` / `--version`) | Phase 1 scaffold only; zero GNSS math |
| Integrated Lab Stack | `NLGCP-E2E-01` (`E2E-01` to `E2E-15`) | `15/15` PASS; `3` integration defects caught & fixed; `10/10` fault-injection tests PASS | Strictly `LABORATORY_LOOPBACK_BENCHMARK_ONLY` (`127.0.0.1`) |
| Cryptographic Archive | `nlgcp archive verify --verify-nested` | Exit `0` (`18/18` available datasets, `24/24` artefacts, `311/311` nested B-02 outputs, `5/5` hashed tools, `0` mismatches) | External vault `${NLGCP_DATA_ROOT}` was unmounted during the 2026-12-08 audit |

### 7.2 Integrated End-to-End Laboratory Verification (`NLGCP-E2E-01`)

The `NLGCP-E2E-01` campaign (`docs/research/nlgcp_e2e_system_validation.md`, commit `2706354`) exercised live local Docker Compose services (`PostGIS 17-3.5` at Alembic head `9c4a7e2f1b08`, `NATS 2.11` JetStream, `Redis 8`, Go `gnss-ingestor`, FastAPI `apps/api`, and Next.js `apps/web`) alongside authentic archived Nigerian data replay and failure-injection probes. Crucially, live execution uncovered and resolved three real cross-component integration defects: (1) an `AttributeError` on `/api/v1/caster/mountpoints` (`v1_router.py:227`) when attached to a live `LocalNtripCaster`; (2) a publisher rejection (`publisher.py:335`) blocking `VRS_EXPERIMENTAL_FIXED` frames on isolated `experimental_vrs_only` mountpoints; and (3) a JSON key mismatch (`v1_router.py:99`) reading security finding counts from `security_findings_register.json`.

Live verification confirmed both PostgreSQL `OPERATIONAL_APPROVED` `CHECK` constraints blocked prohibited inserts, `10/10` NATS TCP publish/subscribe round-trips succeeded (median `0.441 ms` loopback), Redis responded `+PONG` (`1.293 ms`), Go `gnss-ingestor` served HTTP `200` on `/health`, `/live`, `/ready`, and `/status` with clean `SIGTERM` exit `0`, FastAPI served all routes HTTP `200` with `POST` returning `405` and zero leaked secrets, Slowloris connections terminated within `1,002.9 ms` (`SEC-07`), and Mission Control 2.0 rendered all mandatory operational safety banners verbatim.

### 7.3 Architectural Verification Indicators Linked to Companion Experimental Study

While full experimental methodology, multi-GNSS positioning tables, RTCM quantisation forensics, and statistical analyses belong exclusively to `Publication 2`, three high-level empirical outcomes directly validated NLGCP's architectural decisions:

1. **Validation of `ADR-008` (Local Service Cells) and `ADR-011` (Fail-Closed `BEST = ZERO`):** Archived Nigerian LOOCV demonstrated substantial atmospheric interpolation gains inside nine-station convex hulls (`2011`) while sparse four-station perimeter extrapolation (`2024`) remained `ZERO`-dominated, confirming that regional service cells rather than a monolithic national surface are architecturally required.
2. **Validation of `ADR-012` (Hybrid Fallback):** Offline Fixed-VRS demonstrated feasibility of integer-preserving synthesis (`583/583` exact zero narrow-lane triangle closures and centimetre-level guard-validated VRS FIX on 2011 archives), yet physical-anchor `est-stec` substantially outperformed Fixed-VRS over full 24-hour sessions at 200 km to 520 km station spacing, validating the mandatory single-base fallback path.
3. **Validation of `ADR-002`/`ADR-009` (Pinned Engines & Reproducibility):** Phase 14D and Phase 14E independent closure audits confirmed zero positioning discrepancies across 16 and 56 full-24-hour runs respectively, with Phase 14E formally closed as `ACCEPTED WITH DOCUMENTED LIMITATIONS` and Phase 14F remaining `PLANNED / NOT STARTED`.

---

## 8. Discussion

### 8.1 Architectural Contribution and Local Adaptability

The primary scholarly contribution of NLGCP lies not in claiming novel GNSS estimation mathematics, but in demonstrating a **fail-closed, locally adaptable systems engineering architecture** specifically matched to sparse, equatorial developing-region CORS environments. Conventional commercial NRTK platforms typically assume homogeneous, dense (`30 km` to `70 km`) reference networks, stable commercial fibre/cellular backhaul, and authoritative institutional metadata. NLGCP inverts these assumptions through four coordinated mechanisms: (1) pilot-derived parameterisation preventing premature threshold hard-coding; (2) source-independent provider schemas (`ADR-001`) enabling gradual regional densification around NIGNET; (3) multi-layer fail-closed safety invariants extending from algorithmic guards (`FalseFixGuard`, hull containment) through REST APIs and UI annunciators down to relational SQL `CHECK` constraints; and (4) strict separation between research experimentation and operational service promotion.

### 8.2 Open-Source Integration and Reproducibility

By integrating strictly unmodified, SHA-256-verified scientific binaries (`RTKLIB v2.4.2-p13`, `PRIDE PPP-AR 3.2.8`, `ESA gLAB 6.0.0`) rather than maintaining opaque forks, NLGCP isolates upstream software defects cleanly (such as RTKLIB `src/rinex.c:730` and `zdres()`, or gLAB `input.c:864`) and enables independent forensic reproduction. Pairing this binary discipline with the B-00 JSON Schema archive (`research/archive/`) and immutable external storage (`ADR-009`) creates a reusable reproducibility template for applied geodetic software engineering.

### 8.3 Scalability, Deployment Feasibility, and Applications for Nigeria

The four-plane separation allows independent scaling of correction transport and control-plane workloads once security remediation is complete. Preliminary infrastructure feasibility analysis (`docs/research/supervisor_meeting_2026/deployment_cost_estimate.md`, checked 4 December 2026 under `ADR-010` single-host and split-VPS Docker Compose topologies without Kubernetes) indicates that cloud compute for a research demonstration node (`~$13.50/month`) or a split-plane pilot (`~$98 to $108/month`) is modest relative to physical CORS capital expenditure, whereas GNSS hardware, field validation campaigns, Nigerian 4G/5G connectivity, and commercial CORS subscriptions remain external cost items (`[VALUE REQUIRED]` pending formal quotations). Once matured through Phases 14F, 15, and 16, such a locally adaptable framework could support Nigerian university geodetic testbeds, regional cadastral/engineering survey cells (for example, around Abuja/FCT or southern industrial corridors), and institutional NIGNET quality monitoring.

---

## 9. Limitations and Future Work

Honest assessment of NLGCP's implementation maturity reveals substantive engineering, security, data, and validation limitations that strictly preclude operational service deployment (`OPERATIONAL_APPROVED = FORBIDDEN`):

1. **Unimplemented Real-Time Native Daemons:** `services/nrtk-engine` (C/C++) remains a Phase 1 `--health` stub with zero real-time network processing, and `services/station-monitor` remains an empty `README.md` stub. Real-time streaming quality control and live NRTK ambiguity resolution are not implemented.
2. **Conceptual NRTK Representations and Blocked Operational VRS/Atmosphere:** FKP (`RTCM 1034/1035`) and MAC (`RTCM 1014 to 1017`) are entirely unimplemented. Operational VRS remains locked to `VRS_GEOMETRY_ONLY` (`BLOCKED`), operational atmospheric modelling remains locked to `BEST = ZERO`, and live dynamic NMEA GGA rover re-centering is not implemented.
3. **Database, Messaging, and Frontend Runtime Gaps:** Despite activating the PostGIS extension, zero PostGIS `geometry` or `geography` columns exist in Alembic migrations (`station_coordinates` stores `NUMERIC` fields), and `/api/v1/stations` reads static CSV catalogues rather than querying PostgreSQL. The Python runtime uses an in-process `BoundedEventBus` rather than live NATS JetStream streaming (`BE-02`), Go-to-NATS RTCM publishing is unwired in `gnss-ingestor`, `Redis 8` has zero application consumers, Prometheus/Grafana alerting is absent, `services/correction-service` lacks containerisation (`SEC-10`), Mission Control 2.0 omits MapLibre GL and a Phase 14E ROTI/DOP UI panel, and the `CP-01` Customer Portal remains a static client-side demo prototype with zero backend, authentication, billing, or browser visual QA.
4. **Open Non-Loopback Security Findings (`SEC-01` to `SEC-13`):** While laboratory loopback controls are verified (`SEC-14 = VERIFIED_LAB_CONTROL`), all thirteen findings `SEC-01` to `SEC-13` remain formally `OPEN` in `security_findings_register.json` (with B-08 lab code fixes on `SEC-03/04/05/07/09/11` awaiting formal Phase 15 audit, and TLS/NTRIPS `SEC-01`, API authentication/RBAC `SEC-02`, Compose/NATS/Redis credentials `SEC-06`, sourcetable auth `SEC-08`, containerisation `SEC-10`, `SEC-12`, and `SEC-13` unaddressed). Nine findings explicitly block non-loopback deployment (`Gate 3 BLOCKED`).
5. **External CORS, Physical Rover, WAN Latency, and Dataset Gaps:** Live Nigerian CORS ingestion is `BLOCKED_EXTERNAL_ACCESS` (zero live streams ingested), commercial physical rover HIL and ISO 17123-8 field campaigns are `BLOCKED_HARDWARE_ACCESS` (Phase 16 Not Started), WAN/cellular correction latency is `NOT MEASURED` (`127.0.0.1` loopback only), verified 2024 archives cover a single day (`DOY 026`, `>=105.6 km`, zero `<50 km` native RINEX 3.04 baselines, 0% BeiDou), and Phase 4 QC thresholds remain `PROVISIONAL`.

### Future Architectural Roadmap (All Planned / Not Started)

- **Phase 14F (`PLANNED / NOT STARTED`):** Track A (loopback/offline) requires approving proposed `ADR-013` to benchmark a modern parallel RTKLIB branch (`demo5`/`v2.4.3-b34`) resolving `MAXPRNGAL=30`, `rinex.c:730`, PAR, and RTCM `1230`, alongside acquiring `<50 km` Nigerian native RINEX 3.04 datasets (Gate 2) and resolving Phase 14E code audit items `F1` to `F5`.
- **Phase 15 (`NOT STARTED`):** Remediate and independently audit `SEC-01` to `SEC-13` (TLS/NTRIPS, managed credential hashing and API RBAC, secrets management, NATS/Redis auth, `correction-service` containerisation, Prometheus/Grafana observability, encrypted PostgreSQL backups, and PostGIS spatial column migration) prior to lifting the `127.0.0.1` boundary via a superseding ADR.
- **Phase 16 and Phase 17 (`NOT STARTED`):** Onboard authorised live Nigerian CORS streams, implement live `station-monitor` and real-time NRTK services, execute physical multi-GNSS rover ISO 17123-8 field validation on surveyed `IGS20` monuments, and evaluate controlled regional pilot readiness.

---

## 10. Conclusion

This paper presented the architectural design, requirements methodology, modular implementation, and verification assessment of the Nigeria Localised GNSS Correction Platform (NLGCP). Confronted with sparse national CORS geometry, equatorial ionospheric irregularities, steep tropospheric wet-delay gradients, and fragmented provider access, NLGCP establishes a four-plane, fail-closed engineering framework governed by twelve formal Architecture Decision Records (`ADR-001` to `ADR-012`), pilot-derived parameterisation, regional service-cell adaptability, unmodified pinned GNSS engines, and cryptographic B-00 research provenance. Automated static analysis, multi-language unit and integration testing (`945` Python tests, `66` frontend tests, `30+` Go tests, `15/15` integrated loopback checks), and schema-verified archive audits demonstrate strong software engineering coherence in a local laboratory setting. Equally importantly, transparent separation of implemented, partially implemented, experimental, conceptual, and blocked subsystems clarifies the exact engineering, security (`SEC-01` to `SEC-13`), dataset (`<50 km` RINEX 3.04), external CORS (`BLOCKED_EXTERNAL_ACCESS`), and physical rover (`BLOCKED_HARDWARE_ACCESS`) prerequisites that must be satisfied before operational Network RTK services can be commissioned in Nigeria.

---

## 11. References

1. Adebomehin, A. A. (2016). *OSGoF NIGNET Presentation* (Slides 39–40 provisional 2011-01-01 coordinate table). Office of the Surveyor General of the Federation (OSGoF), August 2016. `[VERIFICATION REQUIRED: confirm full presentation title, event venue, and public archive URL]`
2. Altamimi, Z., Rebischung, P., Collilieux, X., Métivier, L., and Chanard, K. (2023). ITRF2020: an augmented reference frame refining the modeling of nonlinear station motions. *Journal of Geodesy*, 97, Article 47. https://doi.org/10.1007/s00190-023-01738-w
3. Bolaji, O. S., Adeniyi, J. O., Radicella, S. M., and Doherty, P. H. (2012). Variability of total electron content over an equatorial West African station during low solar activity. *Radio Science*, 47, RS1001. https://doi.org/10.1029/2011RS004812
4. Docker Inc. *Docker Compose Documentation*. Available at: https://docs.docker.com/compose/
5. ESA / gAGE-UPC. *gLAB: GNSS-Lab Tool Suite, Version 6.0.0*. `[VERIFICATION REQUIRED: add peer-reviewed gLAB paper citation, author list, year, and official manual URL]`
6. FastAPI Contributors. *FastAPI Framework Documentation*. Available at: https://fastapi.tiangolo.com/
7. Federal Agency for Cartography and Geodesy (BKG). *BKG NTRIP Information and Caster Resources*. Available at: https://igs.bkg.bund.de/ntrip/
8. Geng, J., Chen, X., Pan, Y., Mao, S., Li, C., Zhou, J., and Zhang, K. (2019). PRIDE PPP-AR: an open-source software for GPS PPP ambiguity resolution. *GPS Solutions*, 23, 91. https://doi.org/10.1007/s10291-019-0888-1
9. Henning, W. (2014). *User Guidelines for Single Base Real Time GNSS Positioning*, Version 3.1. NOAA National Geodetic Survey (NGS). `[VERIFICATION REQUIRED: confirm exact NOAA/NGS publication URL, month, and pagination]`
10. International GNSS Service (IGS). *IGS Formats and Standards* (RINEX, SINEX, SP3, IONEX, Bias-SINEX, SSR). Available at: https://igs.org/formats-and-standards/
11. International GNSS Service (IGS). *IGS Real-Time Service Formats*. Available at: https://igs.org/rts/formats/
12. Jatau, B., Fernandes, R. M. S., Adebomehin, A., and Gonçalves, N. (2010). NIGNET: The New Permanent GNSS Network of Nigeria. *Proceedings of the FIG Congress 2010*, Sydney, Australia, 11–16 April 2010, Paper No. 4549. `[VERIFICATION REQUIRED: confirm direct FIG proceedings PDF URL and author initials]`
13. JSON Schema Organisation. *JSON Schema Specification Draft 2020-12*. Available at: https://json-schema.org/draft/2020-12/schema
14. Landau, H., Vollath, U., and Chen, X. (2002). Virtual Reference Station Systems. *Journal of Global Positioning Systems*, 1(2), 137–143. `[VERIFICATION REQUIRED: confirm DOI 10.5081/jgps.1.2.137 resolution and publisher metadata]`
15. Leandro, R., Santos, M., and Langley, R. B. (2006). UNB Neutral Atmosphere Models: Development and Performance. *Proceedings of the ION National Technical Meeting (NTM)*. `[VERIFICATION REQUIRED: confirm venue, dates, and page numbers]`
16. NATS Authors. *NATS JetStream Documentation*. Available at: https://docs.nats.io/nats-concepts/jetstream
17. Niell, A. E. (1996). Global mapping functions for the atmosphere delay at radio wavelengths. *Journal of Geophysical Research*. `[VERIFICATION REQUIRED: confirm volume 101(B2), pages 3227–3246, and DOI]`
18. Odolinski, R., Teunissen, P. J. G., and Odijk, D. (2015). Combined BDS, Galileo, QZSS and GPS single-frequency RTK. *GPS Solutions*, 19(1), 151–163. https://doi.org/10.1007/s10291-014-0376-6
19. Pi, X., Mannucci, A. J., Lindqwister, U. J., and Ho, C. M. (1997). Monitoring of global ionospheric irregularities using the worldwide GPS network. *Geophysical Research Letters*, 24(18), 2283–2286. https://doi.org/10.1029/97GL02273
20. PostgreSQL Global Development Group and PostGIS Project Steering Committee. *PostgreSQL and PostGIS Documentation*. Available at: https://www.postgresql.org/docs/current/ and https://postgis.net/
21. RTCM Special Committee No. 104 (2011). *RTCM Standard 10410.1: Networked Transport of RTCM via Internet Protocol (NTRIP), Version 2.0*. Arlington, VA: RTCM. `[VERIFICATION REQUIRED: confirm exact revision and amendment date]`
22. RTCM Special Committee No. 104 (2016). *RTCM Standard 10403.3: Differential GNSS (Global Navigation Satellite Systems) Services, Version 3*. Arlington, VA: RTCM. `[VERIFICATION REQUIRED: confirm exact edition and amendment number]`
23. Schaer, S., Gurtner, W., and Feltens, J. (1998). IONEX: The IONosphere Map EXchange Format Version 1. *Proceedings of the IGS Analysis Centers Workshop*. `[VERIFICATION REQUIRED: confirm workshop location, editors, and page numbers]`
24. Takasu, T., and Yasuda, A. (2009). Development of the low-cost RTK-GPS receiver with an open source program package RTKLIB. *International Symposium on GPS/GNSS*, Jeju, Korea, 4–6 November 2009. Software repository: https://github.com/tomojitakasu/RTKLIB (`v2.4.2-p13`, commit `71db0ffa`). `[VERIFICATION REQUIRED: confirm proceedings page numbers]`
25. Teunissen, P. J. G. (1995). The least-squares ambiguity decorrelation adjustment: a method for fast GPS integer ambiguity estimation. *Journal of Geodesy*, 70(1–2), 65–82. https://doi.org/10.1007/BF00863419
26. Teunissen, P. J. G., and Montenbruck, O. (Eds.). (2017). *Springer Handbook of Global Navigation Satellite Systems*. Cham: Springer. https://doi.org/10.1007/978-3-319-42928-1
27. Teunissen, P. J. G., and Verhagen, S. (2009). The GNSS ambiguity ratio-test revisited: a better way of using it. *Survey Review*, 41(312), 138–151. https://doi.org/10.1179/003962609X390058
28. Weber, G., Dettmering, D., and Gebhard, H. (2005). Networked Transport of RTCM via Internet Protocol (NTRIP). In F. Sansò (Ed.), *A Window on the Future of Geodesy* (IAG Symposia, Vol. 128, pp. 60–64). Berlin: Springer. https://doi.org/10.1007/3-540-27432-4_11
