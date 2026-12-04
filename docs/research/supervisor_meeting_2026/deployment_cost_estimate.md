# NLGCP Deployment Architecture & Preliminary Cost Estimate

**Document Date:** 2026-12-04  
**Classification:** Preliminary Research Pilot Budget Estimate (Not a Procurement Quote)  
**Operational Approval State:** `OPERATIONAL_APPROVED = FORBIDDEN` (Non-loopback deployment remains blocked until Phase 15 security remediation of `SEC-01`, `SEC-02`, `SEC-06`, `SEC-10`)

---

## 1. Existing vs Planned Deployment Architecture

### Existing Infrastructure in Repository (`127.0.0.1` Loopback Lab)
Verified directly from `compose.yml`, `apps/api/Dockerfile`, `apps/web/Dockerfile`, `services/gnss-ingestor/Dockerfile`, and `docs/operations/DEPLOYMENT_STATUS.md`:
- **API Service (`apps/api`):** Containerized FastAPI (`python:3.12-slim`, non-root user `65532`, read-only `/api/v1/*`).
- **Web Operations Centre (`apps/web`):** Containerized Next.js standalone (`node:20-alpine`, non-root user `node`).
- **GNSS Ingestor (`services/gnss-ingestor`):** Containerized Go 1.24 binary (`alpine:3.22`, non-root `nlgcp`, HTTP timeouts hardened in B-08).
- **Database, Message Broker & Cache (`compose.yml`):** `postgis/postgis:17-3.5` (Alembic head `9c4a7e2f1b08`, 16 tables + SQL `CHECK` constraints), `nats:2.11-alpine` (JetStream), `redis:8-alpine`.
- **GNSS Processing & NTRIP Correction Service (`services/correction-service`):** Implemented in Python (`LocalNtripCaster`, `LocalNtripClient`, `GnssProcessingManager`, `HistoricalReplayOrchestrator`, Phase 14E WIP), **not yet containerized** (`SEC-10`) and strictly locked to `127.0.0.1`.

### Planned Research Pilot Architecture (Per ADR-010: Docker Compose, No Kubernetes)
Before exposing any endpoint beyond `127.0.0.1`:
1. **Reverse Proxy & TLS Termination (`SEC-01`):** Caddy or Nginx terminating TLS 1.2/1.3 for HTTPS (API/UI) and NTRIP-over-TLS (`NTRIPS`) + strict firewall rules.
2. **Authentication, Secrets & Internal Bus Security (`SEC-02`, `SEC-06`):** Managed hashed/rotatable credentials, RBAC on `apps/api`, remove `CHANGE_ME` Postgres defaults, enable NATS & Redis authentication/TLS.
3. **Correction Service Containerization (`SEC-10`):** Add minimal non-root Dockerfile for `services/correction-service` + pinned RTKLIB runtime + CI secret/container scanning.
4. **Immutable Archive & Offsite Backup:** Object storage / Storage Box for SHA-256 verified raw RINEX/RTCM archives and nightly encrypted PostgreSQL backups (tested via restore drills per Baseline Doc 19).
5. **Monitoring & Alerting:** Lightweight open-source stack (Prometheus + Grafana or host metrics + alert webhooks) monitoring NTRIP uptime, stream continuity, ROTI/DOP, and disk space.

---

## 2. Exchange Rate Basis (Explicit Estimate)

- **Reference Source:** Central Bank of Nigeria (CBN) Official Exchange Rate (checked `2026-12-04`)
- **Official Central Rate Used:** **`₦1,384.06 / USD`** *(Buying: `₦1,383.56`, Selling: `₦1,384.56`)*
- **Market Sensitivity Note:** Parallel/commercial FX rates trade higher (~`₦1,450–₦1,460 / USD`), and Nigerian bank/card cross-border settlements may add FX spreads or fees. All NGN values below are **preliminary estimates** using `₦1,384.06 / USD`.
- **EUR-to-USD Conversion Assumption (for Hetzner EU rates):** `1 EUR ≈ $1.10 USD` (illustrative estimate).

---

## 3. Cloud Infrastructure Hosting Options (Monthly & Annual Estimates)

### Option A — Tier 1: Low-Cost Research Demonstration Deployment (Single VPS, Hetzner Cloud EU)
Suitable for controlled research demonstrations, archived replay, single-base/limited multi-station RTCM testing, and Operations Centre hosting (non-HA).

| Component | Specification / Provider | Est. Monthly (USD) | Est. Monthly (NGN)* | Pricing Basis (Official, 2026-12-04) |
|---|---|---:|---:|---|
| Primary Compute VPS (API, Web, GNSS, NTRIP, PostGIS, NATS, Redis) | Hetzner Cloud **CX32** (4 vCPU, 8 GB RAM, 80 GB SSD, 20 TB egress) | ~$7.50 | ~₦10,380 | Official €6.80/mo excl. VAT (~$7.50 at €1=$1.10); IPv4 ~€0.50/mo if separate |
| Offsite Archive & DB Backup Storage | Hetzner **Storage Box BX11** (1 TB RAID, SFTP/Rsync, unlimited traffic) | ~$5.00 | ~₦6,920 | Official ~€3.81–€4.35/mo (~$4.80–$5.00) |
| Domain Registration & DNS | Cloudflare Registrar (`.com` / `.org`) + Cloudflare Free DNS & DDoS | ~$1.00 | ~₦1,384 | Official at-cost `$11.17/yr` for `.com` (`$0.93/mo`) |
| TLS Certificates & Monitoring | Let's Encrypt TLS + Self-hosted OSS (Caddy + Prometheus/Grafana) | $0.00 | ₦0 | Open-source / free |
| Outbound Data Transfer | 20 TB/month included on VPS | $0.00 | ₦0 | Far exceeds pilot RTCM/API volume (<50 GB/mo) |
| **Tier 1 Recurring Total** | **Single-Node Research Demo** | **~$13.50 / mo** | **~₦18,685 / mo** | **Annualized: ~$162 / yr (~₦224,218 / yr)** |

*(Alternative US/AWS Single-Node Low-Cost Option: AWS Lightsail 4 GB RAM / 2 vCPU / 80 GB SSD / 4 TB transfer = `$20.00/mo` + S3/Snapshots `~$5/mo` + Domain `$1/mo` ≈ **`$26.00/mo` / `~₦35,986/mo`**.)*

---

### Option B — Tier 2: More Capable Research Pilot Deployment (Split Services, DigitalOcean)
Separates the real-time GNSS/NTRIP correction host from the control plane/web UI, adds Managed PostgreSQL and S3-compatible object storage (aligned with ADR-007 isolation).

| Component | Specification / Provider | Est. Monthly (USD) | Est. Monthly (NGN)* | Pricing Basis (Official, 2026-12-04) |
|---|---|---:|---:|---|
| Correction Plane Node (GNSS Core, NTRIP Caster, NATS) | DigitalOcean Droplet (8 GB RAM, 4 vCPU, 160 GiB SSD, 5 TB transfer) | $48.00 | ~₦66,435 | Official Basic Regular SSD `$48/mo` |
| Control Plane Node (FastAPI, Next.js UI, Redis, Reverse Proxy) | DigitalOcean Droplet (4 GB RAM, 2 vCPU, 80 GiB SSD, 4 TB transfer) | $24.00 | ~₦33,217 | Official Basic Regular SSD `$24/mo` |
| Managed Database | DigitalOcean Managed PostgreSQL (Single-Node starter, 1 GiB RAM) | $15.00 | ~₦20,761 | Official entry tier `$15/mo` (HA standby doubles to `$30/mo`) |
| Object Storage (Raw Archives & Backups) | DigitalOcean **Spaces** (250 GiB storage + 1 TiB outbound) | $5.00 | ~₦6,920 | Official `$5/mo` base (`$0.02/GiB` overage) |
| VM Snapshots / Automated Backups | Droplet weekly backups (~20% of droplet or manual snapshots) | ~$5.00–$14.40 | ~₦6,920–₦19,930 | Est. ~$5 snapshots (or 20% automated backup) |
| Domain, DNS & TLS | Cloudflare Registrar `.com` + Free DNS + Let's Encrypt | ~$1.00 | ~₦1,384 | Official `$11.17/yr` |
| Optional Managed Monitoring / Alerts | Self-hosted OSS (`$0`) or entry hosted alerts (`$10`) | $0.00–$10.00 | ₦0–₦13,841 | Optional |
| **Tier 2 Recurring Total** | **Split-Plane Research Pilot** | **~$98–$108 / mo** | **~₦135,638–₦149,478 / mo** | **Annualized: ~$1,176–$1,296 / yr (~₦1.63M–₦1.79M / yr)** |

*(AWS Lightsail equivalent split-plane tier: 8 GB `$40` + 4 GB `$20` + Managed DB `$15` + S3 250 GB `~$6` + Domain `$1` ≈ **`$82/mo` / `~₦113,493/mo`** before egress >100 GB.)*

---

### One-Off Cloud Setup Costs
| Item | Est. One-Off (USD) | Est. One-Off (NGN)* | Notes |
|---|---:|---:|---|
| Domain initial registration (1st year) | $11.17 | ~₦15,460 | Included in monthly amortized figure above |
| Initial server hardening & TLS setup | $0.00 | ₦0 | Performed by researcher (no external DevOps contractor) |

---

## 4. Strict 5-Category Budget Separation (Non-Cloud Costs)

Per scientific and budgeting discipline, **no prices are invented** for GNSS hardware, CORS access, Nigerian field logistics, or mobile data subscriptions:

| Budget Category | Status | Scope & Notes | Potential Departmental Contribution |
|---|---|---|---|
| **1. Cloud Infrastructure** | **Estimated Above** | Tier 1: `~$13.50/mo` (`~₦18.7k`); Tier 2: `~$98–$108/mo` (`~₦135.6k–₦149.5k`) | Modest research/hosting grant or university server VM allocation |
| **2. GNSS Hardware** | **QUOTATION REQUIRED** | Dual/multi-frequency survey GNSS rover, calibrated geodetic antenna, tripod/tribrach/range pole, battery packs, rugged controller | **High-leverage offset:** Temporary loan/supervised access to existing departmental survey rover eliminates major CapEx |
| **3. Field Validation Campaign** | **QUOTATION REQUIRED** | Site transport, local permissions, monument access, field assistant stipends (if applicable), field consumables | Campus/local test monuments + departmental transport/staff participation reduce cash cost |
| **4. Internet Connectivity** | **QUOTATION REQUIRED** | Nigerian 4G/5G SIM data bundles for field rover/router, backup SIM across 2 carriers, campus uplink for CORS (if needed) | Estimate RTCM multi-GNSS bandwidth ~`10–25 kbps` (`~5–11 MB/hr` per rover); obtain current local ISP/telco bundle tariffs |
| **5. Maintenance & Operations** | **Researcher-Managed** | OS security patching, backup restore drills, log review, Phase 15 hardening | Assumes researcher-maintained pilot; **excludes** 24/7 commercial SRE/on-call labor |

---

## 5. Key Assumptions & Exclusions

1. **No Commercial SLA:** Estimates cover an academic research demonstration / controlled pilot (`1–5` concurrent rover connections), not a national multi-region production service.
2. **External CORS Subscription Excluded:** If departmental CORS access is unavailable and a commercial network (e.g., SOGPOS or Corslocate NG) is subscribed to for comparative benchmarking, subscription fees require direct vendor quotation (`QUOTATION REQUIRED`).
3. **Taxes & FX Fees Excluded:** Cloud provider quotes exclude VAT, withholding tax, and Nigerian bank/card FX conversion surcharges.
4. **Latency Consideration:** European data centers (Hetzner Germany/Finland or DigitalOcean London/Frankfurt/Amsterdam) typically offer ~`100–160 ms` RTT to Nigeria—acceptable for RTK differential age (`<1–2 s` tolerance), though empirical WAN RTT must be measured during Phase 14F Stage 3.
5. **Security Gate Prerequisite:** Hosting spend should only begin once Phase 15 security items (`SEC-01`, `SEC-02`, `SEC-06`, `SEC-10`) are implemented so no unencrypted or unauthenticated NTRIP/API service is ever exposed to the public internet.
