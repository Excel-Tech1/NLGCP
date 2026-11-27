"use client";

import { useCallback, useEffect, useState } from "react";

const DEFAULT_API_BASE =
  process.env.NEXT_PUBLIC_NLGCP_API_URL ?? "http://127.0.0.1:8000";

type HealthSummary = {
  timestamp_utc?: string;
  service?: string;
  process_health?: string;
  control_plane_separated_from_correction_plane?: boolean;
  caster_status?: string;
  database_status?: string;
  nats_status?: string;
  ingestor_status?: string;
  event_bus_stats?: {
    schema_version?: string;
    retained?: number;
    max_retained?: number;
    published_total?: number;
    evicted_total?: number;
    handler_errors_total?: number;
  } | null;
  scientific_validity?: string;
  operational_approved?: boolean;
};

type StationEpoch = {
  epoch_window?: string;
  reference_frame?: string;
  verification_status?: string;
  truth_ready?: boolean;
};

type StationEntry = {
  station_id: string;
  live_stream_connected: boolean;
  scientific_validity: string;
  epochs: StationEpoch[];
};

type StationsResponse = {
  count?: number;
  live_cors_ingestion_status?: string;
  stations?: StationEntry[];
};

type EngineStatus = {
  decision_policy_version?: string;
  phase6_operational_spatial_default?: string;
  phase7_operational_vrs_mode?: string;
  operational_vrs_permitted?: boolean;
  operational_approved?: boolean;
  operational_classification_policy?: string;
  active_blockers?: string[];
};

type RtcmStats = {
  operational_approved?: boolean;
  counters?: {
    requests_total?: number;
    frames_encoded_total?: number;
    admission_blocked_total?: number;
  };
  message_families?: Array<{ family_id: string; status: string }>;
};

type CasterStatus = {
  attached?: boolean;
  caster_status?: string;
  network_boundary?: string;
  listen_host?: string;
  listen_port?: number;
  active_clients?: number;
  rtcm_frames_received?: number;
  rtcm_frames_transmitted?: number;
  crc_failures?: number;
  connection_errors?: number;
  last_stream_activity_utc?: string | null;
};

type CasterMountpoints = {
  attached?: boolean;
  mountpoints?: Array<{
    name: string;
    format: string;
    format_details?: string;
    nav_system: string;
    synthetic_only: boolean;
    experimental_vrs_only: boolean;
    operational_approved: boolean;
  }>;
};

type CasterClients = {
  active_count?: number;
  sessions?: Array<{
    client_id: string;
    mountpoint: string;
    ntrip_version: string;
    frames_sent: number;
  }>;
};

type DiagnosticsSummary = {
  control_plane_health?: string;
  caster_health?: Record<string, string>;
  security_findings_summary?: { open?: number; total?: number };
};

type DiagnosticsErrors = {
  count?: number;
  events?: Array<{
    timestamp_utc: string;
    event_type: string;
    reason_code: string;
    detail: string;
  }>;
};

type ReadinessLedger = {
  operational_approved?: boolean;
  operational_classification?: string;
  gates?: Record<string, string>;
  notice?: string;
};

type DashboardSnapshot = {
  apiReachable: boolean;
  apiError: string | null;
  fetchedUtc: string | null;
  health: HealthSummary | null;
  stations: StationsResponse | null;
  engine: EngineStatus | null;
  rtcm: RtcmStats | null;
  casterStatus: CasterStatus | null;
  mountpoints: CasterMountpoints | null;
  clients: CasterClients | null;
  diagnostics: DiagnosticsSummary | null;
  errors: DiagnosticsErrors | null;
  readiness: ReadinessLedger | null;
};

const EMPTY_SNAPSHOT: DashboardSnapshot = {
  apiReachable: false,
  apiError: null,
  fetchedUtc: null,
  health: null,
  stations: null,
  engine: null,
  rtcm: null,
  casterStatus: null,
  mountpoints: null,
  clients: null,
  diagnostics: null,
  errors: null,
  readiness: null,
};

async function fetchJson<T>(url: string, signal: AbortSignal): Promise<T | null> {
  try {
    const res = await fetch(url, {
      method: "GET",
      headers: { Accept: "application/json" },
      cache: "no-store",
      signal,
    });
    if (!res.ok) return null;
    return (await res.json()) as T;
  } catch {
    return null;
  }
}

function fmt(value: string | number | boolean | null | undefined): string {
  if (value === null || value === undefined || value === "") {
    return "NOT AVAILABLE";
  }
  return String(value);
}

export default function OpsDashboard() {
  const [data, setData] = useState<DashboardSnapshot>(EMPTY_SNAPSHOT);
  const [loading, setLoading] = useState<boolean>(false);

  const loadSnapshot = useCallback(async () => {
    const controller = new AbortController();
    setLoading(true);
    const base = DEFAULT_API_BASE.replace(/\/+$/, "");
    const [
      health,
      stations,
      engine,
      rtcm,
      casterStatus,
      mountpoints,
      clients,
      diagnostics,
      errors,
      readiness,
    ] = await Promise.all([
      fetchJson<HealthSummary>(`${base}/api/v1/health/summary`, controller.signal),
      fetchJson<StationsResponse>(`${base}/api/v1/stations`, controller.signal),
      fetchJson<EngineStatus>(`${base}/api/v1/correction/engine/status`, controller.signal),
      fetchJson<RtcmStats>(`${base}/api/v1/correction/rtcm/stats`, controller.signal),
      fetchJson<CasterStatus>(`${base}/api/v1/caster/status`, controller.signal),
      fetchJson<CasterMountpoints>(`${base}/api/v1/caster/mountpoints`, controller.signal),
      fetchJson<CasterClients>(`${base}/api/v1/caster/clients`, controller.signal),
      fetchJson<DiagnosticsSummary>(`${base}/api/v1/diagnostics`, controller.signal),
      fetchJson<DiagnosticsErrors>(`${base}/api/v1/diagnostics/errors?limit=10`, controller.signal),
      fetchJson<ReadinessLedger>(`${base}/api/v1/readiness/scientific`, controller.signal),
    ]);

    const reachable = health !== null;
    setData({
      apiReachable: reachable,
      apiError: reachable ? null : `Control-plane API unreachable at ${base}`,
      fetchedUtc: new Date().toISOString(),
      health,
      stations,
      engine,
      rtcm,
      casterStatus,
      mountpoints,
      clients,
      diagnostics,
      errors,
      readiness,
    });
    setLoading(false);
  }, []);

  useEffect(() => {
    const timer = window.setTimeout(() => {
      void loadSnapshot();
    }, 0);
    return () => window.clearTimeout(timer);
  }, [loadSnapshot]);

  const stationRows = data.stations?.stations ?? [];
  const connectedCount = stationRows.filter((s) => s.live_stream_connected).length;
  const mountpointRows = data.mountpoints?.mountpoints ?? [];
  const faultRows = data.errors?.events ?? [];
  const gateEntries = Object.entries(data.readiness?.gates ?? {});

  return (
    <div className="ops-shell">
      <header className="ops-header">
        <div>
          <p className="eyebrow">Nigeria GNSS Localised Correction Platform (NLGCP)</p>
          <h1>Operations Centre · Read-Only Control Plane</h1>
          <p className="subtitle">
            Backed strictly by loopback <code>/api/v1</code> telemetry. Unavailable metrics report{" "}
            <strong>NOT AVAILABLE</strong> or <strong>UNKNOWN</strong>; no fabricated counts or
            operational RTK claims are displayed.
          </p>
        </div>
        <div className="header-actions">
          <button type="button" className="refresh-btn" onClick={() => void loadSnapshot()} disabled={loading}>
            {loading ? "Refreshing..." : "Refresh Telemetry"}
          </button>
          <p className="meta-note" aria-live="polite">
            API ({DEFAULT_API_BASE}):{" "}
            <strong>{data.apiReachable ? "CONNECTED" : "NOT AVAILABLE"}</strong>
            {data.fetchedUtc ? ` · ${data.fetchedUtc}` : ""}
          </p>
        </div>
      </header>

      <div className="safety-banner" role="status">
        <strong>OPERATIONAL APPROVAL: FORBIDDEN</strong> — Operational Phase 6:{" "}
        <code>{fmt(data.engine?.phase6_operational_spatial_default)}</code> · Operational Phase 7:{" "}
        <code>{fmt(data.engine?.phase7_operational_vrs_mode)}</code> · Scientific Validity:{" "}
        <code>{fmt(data.health?.scientific_validity)}</code>
      </div>

      {data.apiError ? (
        <p className="api-alert" role="alert">
          {data.apiError} — displaying explicit NOT AVAILABLE / UNKNOWN placeholders.
        </p>
      ) : null}

      <main className="ops-grid">
        <section className="panel" aria-labelledby="sec-stations">
          <h2 id="sec-stations">1. Reference Stations</h2>
          <dl className="kv-list">
            <dt>Registered Stations (Catalogue)</dt>
            <dd>{fmt(data.stations?.count)}</dd>
            <dt>Connected Live Streams</dt>
            <dd>{data.stations ? String(connectedCount) : "NOT AVAILABLE"}</dd>
            <dt>Live CORS Ingestion Status</dt>
            <dd>{fmt(data.stations?.live_cors_ingestion_status)}</dd>
            <dt>Last Live Observation Received</dt>
            <dd>NOT AVAILABLE</dd>
            <dt>Live Observation Continuity / QC Warnings</dt>
            <dd>UNKNOWN (offline archive provenance only)</dd>
          </dl>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">Station</th>
                  <th scope="col">Live Stream</th>
                  <th scope="col">Verified Epochs</th>
                  <th scope="col">Provenance Scope</th>
                </tr>
              </thead>
              <tbody>
                {stationRows.length === 0 ? (
                  <tr>
                    <td colSpan={4}>NOT AVAILABLE</td>
                  </tr>
                ) : (
                  stationRows.map((st) => (
                    <tr key={st.station_id}>
                      <td><code>{st.station_id}</code></td>
                      <td>{st.live_stream_connected ? "CONNECTED" : "DISCONNECTED"}</td>
                      <td>{st.epochs.map((e) => `${e.epoch_window ?? "?"}:${e.reference_frame ?? "?"}`).join(", ") || "UNKNOWN"}</td>
                      <td>{st.scientific_validity}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel" aria-labelledby="sec-processing">
          <h2 id="sec-processing">2. Processing &amp; Scientific Gates</h2>
          <dl className="kv-list">
            <dt>Active Real-Time Processing Jobs</dt>
            <dd>NOT AVAILABLE</dd>
            <dt>Decision Policy Version</dt>
            <dd>{fmt(data.engine?.decision_policy_version)}</dd>
            <dt>Operational Atmospheric Model</dt>
            <dd>{fmt(data.engine?.phase6_operational_spatial_default)}</dd>
            <dt>Operational VRS Mode</dt>
            <dd>{fmt(data.engine?.phase7_operational_vrs_mode)}</dd>
            <dt>Operational Classification Policy</dt>
            <dd>{fmt(data.engine?.operational_classification_policy)}</dd>
            <dt>Active Blockers</dt>
            <dd>{data.engine?.active_blockers?.join(", ") || "NOT AVAILABLE"}</dd>
          </dl>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">Readiness Gate</th>
                  <th scope="col">Authoritative State</th>
                </tr>
              </thead>
              <tbody>
                {gateEntries.length === 0 ? (
                  <tr>
                    <td colSpan={2}>NOT AVAILABLE</td>
                  </tr>
                ) : (
                  gateEntries.map(([gate, state]) => (
                    <tr key={gate}>
                      <td><code>{gate}</code></td>
                      <td>{state}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel" aria-labelledby="sec-rtcm">
          <h2 id="sec-rtcm">3. RTCM &amp; NTRIP Caster</h2>
          <dl className="kv-list">
            <dt>Caster Status / Boundary</dt>
            <dd>
              {fmt(data.casterStatus?.caster_status)} · {fmt(data.casterStatus?.network_boundary)}
            </dd>
            <dt>Connected Clients</dt>
            <dd>{fmt(data.clients?.active_count)}</dd>
            <dt>RTCM Frames Received / Transmitted</dt>
            <dd>
              {fmt(data.casterStatus?.rtcm_frames_received)} /{" "}
              {fmt(data.casterStatus?.rtcm_frames_transmitted)}
            </dd>
            <dt>CRC-24Q Failures / Connection Errors</dt>
            <dd>
              {fmt(data.casterStatus?.crc_failures)} / {fmt(data.casterStatus?.connection_errors)}
            </dd>
            <dt>Last Stream Activity (UTC)</dt>
            <dd>{fmt(data.casterStatus?.last_stream_activity_utc)}</dd>
            <dt>RTCM Encoder Counters (Req / Frames / Blocked)</dt>
            <dd>
              {fmt(data.rtcm?.counters?.requests_total)} /{" "}
              {fmt(data.rtcm?.counters?.frames_encoded_total)} /{" "}
              {fmt(data.rtcm?.counters?.admission_blocked_total)}
            </dd>
            <dt>Live Correction Age</dt>
            <dd>NOT AVAILABLE</dd>
          </dl>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">Mountpoint</th>
                  <th scope="col">Format</th>
                  <th scope="col">System</th>
                  <th scope="col">Classification</th>
                </tr>
              </thead>
              <tbody>
                {mountpointRows.length === 0 ? (
                  <tr>
                    <td colSpan={4}>NOT AVAILABLE (no caster attached)</td>
                  </tr>
                ) : (
                  mountpointRows.map((mp) => (
                    <tr key={mp.name}>
                      <td><code>/{mp.name}</code></td>
                      <td>{mp.format} ({mp.format_details ?? "UNKNOWN"})</td>
                      <td>{mp.nav_system}</td>
                      <td>
                        {mp.synthetic_only
                          ? "SYNTHETIC_ONLY"
                          : mp.experimental_vrs_only
                            ? "EXPERIMENTAL_VRS_ONLY"
                            : "UNKNOWN"}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>

        <section className="panel" aria-labelledby="sec-health">
          <h2 id="sec-health">4. System Health &amp; Security</h2>
          <dl className="kv-list">
            <dt>API Control-Plane Process Health</dt>
            <dd>{fmt(data.health?.process_health)}</dd>
            <dt>Database Status</dt>
            <dd>{fmt(data.health?.database_status ?? "UNKNOWN")}</dd>
            <dt>NATS JetStream Status</dt>
            <dd>{fmt(data.health?.nats_status ?? "UNKNOWN")}</dd>
            <dt>Go Ingestor Status</dt>
            <dd>{fmt(data.health?.ingestor_status ?? "UNKNOWN")}</dd>
            <dt>In-Process Event Bus (Published / Retained / Errors)</dt>
            <dd>
              {data.health?.event_bus_stats
                ? `${fmt(data.health.event_bus_stats.published_total)} / ${fmt(data.health.event_bus_stats.retained)} / ${fmt(data.health.event_bus_stats.handler_errors_total)}`
                : "NOT AVAILABLE"}
            </dd>
            <dt>Open Security Findings (Phase 15 Gate)</dt>
            <dd>
              {data.diagnostics?.security_findings_summary
                ? `${fmt(data.diagnostics.security_findings_summary.open)} open / ${fmt(data.diagnostics.security_findings_summary.total)} total`
                : "NOT AVAILABLE"}
            </dd>
            <dt>Five-Dimension Caster Health</dt>
            <dd>
              {data.diagnostics?.caster_health
                ? Object.entries(data.diagnostics.caster_health)
                    .map(([k, v]) => `${k}=${v}`)
                    .join(" · ")
                : "NOT AVAILABLE"}
            </dd>
          </dl>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th scope="col">UTC</th>
                  <th scope="col">Event</th>
                  <th scope="col">Reason</th>
                </tr>
              </thead>
              <tbody>
                {faultRows.length === 0 ? (
                  <tr>
                    <td colSpan={3}>No recent redacted fault events</td>
                  </tr>
                ) : (
                  faultRows.map((ev, idx) => (
                    <tr key={`${ev.timestamp_utc}-${idx}`}>
                      <td><code>{ev.timestamp_utc}</code></td>
                      <td>{ev.event_type}</td>
                      <td>{ev.reason_code}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </section>
      </main>
    </div>
  );
}
