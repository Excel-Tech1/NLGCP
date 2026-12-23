"use client";

import { useMemo } from "react";
import {
  classifyMountpointProvenance,
  classifySubsystemStatus,
} from "../../lib/api/status";
import type {
  CasterClientSession,
  CasterMountpointRecord,
} from "../../lib/api/types";
import { formatBytes, formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { HistoricalReplayPanel } from "../overview/HistoricalReplayPanel";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { InfoCallout } from "../ui/InfoCallout";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

function formatSessionDuration(connectedUtc: string | undefined, nowMs: number | null): string {
  if (!connectedUtc || nowMs === null) {
    return "UNAVAILABLE";
  }
  const startMs = Date.parse(connectedUtc);
  if (Number.isNaN(startMs)) {
    return "UNKNOWN";
  }
  const totalSec = Math.max(0, Math.floor((nowMs - startMs) / 1000));
  const hrs = Math.floor(totalSec / 3600);
  const mins = Math.floor((totalSec % 3600) / 60);
  const secs = totalSec % 60;
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(hrs)}h ${pad(mins)}m ${pad(secs)}s`;
}

export function NtripManagementView() {
  const { snapshot, apiState, isInitialLoading, nowMs } = useTelemetry();
  const casterStatus = snapshot.casterStatus.data;
  const mountpoints = snapshot.mountpoints.data;
  const clients = snapshot.clients.data;
  const diagnostics = snapshot.diagnostics.data;
  const stations = snapshot.stations.data;

  const attached = casterStatus?.attached === true;
  const mpRows = useMemo(() => mountpoints?.mountpoints ?? [], [mountpoints]);
  const sessionRows = useMemo(() => clients?.sessions ?? [], [clients]);
  const reqCounts = useMemo(
    () => casterStatus?.requested_mountpoints ?? {},
    [casterStatus],
  );

  const syntheticMpCount = mpRows.filter((m) => m.synthetic_only).length;
  const replayOrVrsMpCount = mpRows.filter(
    (m) => m.experimental_vrs_only && !m.synthetic_only,
  ).length;
  const liveCorsGate = stations?.live_cors_ingestion_status ?? "BLOCKED_EXTERNAL_ACCESS";

  const mpColumns = useMemo<ReadonlyArray<DataTableColumn<CasterMountpointRecord>>>(
    () => [
      {
        key: "name",
        header: "Mountpoint",
        mono: true,
        sortValue: (m) => m.name,
        render: (m) => (
          <div>
            <code>/{m.name}</code>
            {m.identifier ? <div className="mc-panel-subtitle">{m.identifier}</div> : null}
          </div>
        ),
      },
      {
        key: "format",
        header: "Format / Details",
        mono: true,
        sortValue: (m) => m.format,
        render: (m) => (
          <div>
            <div>{m.format}</div>
            <div className="mc-panel-subtitle">{m.format_details ?? "UNKNOWN"}</div>
          </div>
        ),
      },
      {
        key: "nav",
        header: "GNSS",
        mono: true,
        sortValue: (m) => m.nav_system,
        render: (m) => m.nav_system,
      },
      {
        key: "reqs",
        header: "Reqs",
        mono: true,
        align: "right",
        sortValue: (m) => reqCounts[m.name] ?? 0,
        render: (m) => formatCount(reqCounts[m.name] ?? 0),
      },
      {
        key: "provenance",
        header: "Stream Provenance",
        render: (m) => (
          <ProvenanceBadge
            provenance={classifyMountpointProvenance(m)}
            label={
              m.synthetic_only
                ? "SYNTHETIC_ONLY"
                : m.experimental_vrs_only
                  ? "EXPERIMENTAL_VRS_ONLY"
                  : "UNKNOWN"
            }
          />
        ),
      },
      {
        key: "op",
        header: "Operational",
        render: (m) => (
          <StatusBadge
            state={m.operational_approved ? "DEGRADED" : "BLOCKED"}
            label={m.operational_approved ? "UNEXPECTED" : "FORBIDDEN"}
          />
        ),
      },
    ],
    [reqCounts],
  );

  const clientColumns = useMemo<ReadonlyArray<DataTableColumn<CasterClientSession>>>(
    () => [
      {
        key: "id",
        header: "Client ID",
        mono: true,
        sortValue: (c) => c.client_id,
        render: (c) => <code>{c.client_id}</code>,
      },
      {
        key: "mp",
        header: "Mountpoint",
        mono: true,
        sortValue: (c) => c.mountpoint,
        render: (c) => `/${c.mountpoint}`,
      },
      {
        key: "ver",
        header: "NTRIP",
        mono: true,
        sortValue: (c) => c.ntrip_version,
        render: (c) => c.ntrip_version,
      },
      {
        key: "connected",
        header: "Connected (UTC)",
        mono: true,
        sortValue: (c) => c.connected_utc ?? "",
        render: (c) => formatUtcTimeShort(c.connected_utc),
      },
      {
        key: "duration",
        header: "Duration",
        mono: true,
        render: (c) => formatSessionDuration(c.connected_utc, nowMs),
      },
      {
        key: "frames",
        header: "Frames Sent",
        mono: true,
        align: "right",
        sortValue: (c) => c.frames_sent,
        render: (c) => formatCount(c.frames_sent),
      },
    ],
    [nowMs],
  );

  const healthDimensions = Object.entries(
    casterStatus?.health ?? diagnostics?.caster_health ?? {},
  );

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`NTRIP caster telemetry unreachable at ${snapshot.apiBaseUrl}/api/v1/caster/status`}
          message="Displaying explicit UNAVAILABLE status. Zero mountpoints, clients, or credentials are fabricated."
        />
      ) : null}

      {/* Stream Provenance Classification Strip: Loopback / Synthetic / Replay / Live External */}
      <section
        className="mc-telemetry-bar mc-telemetry-bar--4"
        aria-label="NTRIP stream provenance classification"
      >
        <div
          className={`mc-telemetry-cell mc-telemetry-cell--${attached ? "healthy" : "unavailable"}`}
        >
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">1. Loopback Caster (Stage A)</span>
            <span
              className={`mc-led mc-led--${attached ? "healthy" : "unavailable"}`}
              aria-hidden="true"
            />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {attached ? "ATTACHED · 127.0.0.1" : "DETACHED · 127.0.0.1"}
          </div>
          <div className="mc-telemetry-meta">
            Boundary: {formatValue(casterStatus?.network_boundary, "127.0.0.1_LOOPBACK_ONLY")}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--degraded">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">2. Synthetic Streams</span>
            <span className="mc-led mc-led--degraded" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">{formatCount(syntheticMpCount)}</div>
          <div className="mc-telemetry-meta">SYNTHETIC_ONLY mountpoints</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">3. Recorded Replay / Exp VRS</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">{formatCount(replayOrVrsMpCount)}</div>
          <div className="mc-telemetry-meta">EXPERIMENTAL_VRS_ONLY (non-op)</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">4. Live External (Stage B)</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">BLOCKED</div>
          <div className="mc-telemetry-meta">{liveCorsGate}</div>
        </div>
      </section>

      {/* Caster Counters Strip */}
      <section className="mc-telemetry-bar mc-telemetry-bar--6" aria-label="NTRIP caster counters">
        <div
          className={`mc-telemetry-cell mc-telemetry-cell--${classifySubsystemStatus(
            casterStatus?.caster_status,
          ).toLowerCase()}`}
        >
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Caster Health</span>
            <span
              className={`mc-led mc-led--${classifySubsystemStatus(
                casterStatus?.caster_status,
              ).toLowerCase()}`}
              aria-hidden="true"
            />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {formatValue(casterStatus?.caster_status, "UNKNOWN")}
          </div>
          <div className="mc-telemetry-meta">
            {attached
              ? `${casterStatus?.listen_host ?? "127.0.0.1"}:${casterStatus?.listen_port ?? "?"}`
              : "No caster attached"}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Active / Auth Clients</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {attached
              ? `${formatCount(clients?.active_count)} / ${formatCount(
                  casterStatus?.authenticated_clients_total,
                )}`
              : clients
                ? `${formatCount(clients.active_count)} / N/A`
                : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Loopback lab sessions</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Bytes RX / TX</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {attached
              ? `${formatBytes(casterStatus?.bytes_received)} / ${formatBytes(
                  casterStatus?.bytes_transmitted,
                )}`
              : "DETACHED"}
          </div>
          <div className="mc-telemetry-meta">Throughput rate: NOT AVAILABLE</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">RTCM Frames RX / TX</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {attached
              ? `${formatCount(casterStatus?.rtcm_frames_received)} / ${formatCount(
                  casterStatus?.rtcm_frames_transmitted,
                )}`
              : "DETACHED"}
          </div>
          <div className="mc-telemetry-meta">
            Last activity: {formatUtcTimeShort(casterStatus?.last_stream_activity_utc)}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--degraded">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Auth / Conn Errors</span>
            <span className="mc-led mc-led--degraded" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {attached
              ? `${formatCount(casterStatus?.failed_auth_attempts)} / ${formatCount(
                  casterStatus?.connection_errors,
                )}`
              : "DETACHED"}
          </div>
          <div className="mc-telemetry-meta">Failed auth / socket errors</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--degraded">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Queue / Frame Drops</span>
            <span className="mc-led mc-led--degraded" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {attached
              ? `${formatCount(casterStatus?.queue_overflow_drops)} / ${formatCount(
                  casterStatus?.rejected_frames,
                )}`
              : "DETACHED"}
          </div>
          <div className="mc-telemetry-meta">Overflow / rejected frames</div>
        </div>
      </section>

      {/* Mountpoints & Connected Clients */}
      <div className="mc-grid-2">
        <Panel
          indexTag="NT-01"
          title="Mountpoint Catalogue"
          subtitle="Read-only source table from GET /api/v1/caster/mountpoints"
          headingId="ntrip-mountpoints"
          actions={
            <span className="mc-header-meta mc-mono">
              {mpRows.length} MOUNTPOINTS · ATTACHED: {String(attached).toUpperCase()}
            </span>
          }
          footer={
            <span>
              All loopback mountpoints remain strictly non-operational (
              <code>OPERATIONAL APPROVAL: FORBIDDEN</code>).
            </span>
          }
        >
          <DataTable
            caption="Registered NTRIP mountpoints and provenance"
            columns={mpColumns}
            rows={mpRows}
            rowKey={(m) => m.name}
            loading={isInitialLoading}
            errorMessage={snapshot.mountpoints.errorMessage}
            emptyMessage="No mountpoints registered (loopback caster detached)"
            defaultSortKey="name"
          />
        </Panel>

        <Panel
          indexTag="NT-02"
          title="Connected Client Sessions"
          subtitle="Active read-only session telemetry from GET /api/v1/caster/clients"
          headingId="ntrip-clients"
          actions={
            <StatusBadge
              state={
                clients === null
                  ? "UNKNOWN"
                  : clients.active_count > 0
                    ? "HEALTHY"
                    : "UNAVAILABLE"
              }
              label={clients ? `${clients.active_count} ACTIVE` : "UNKNOWN"}
            />
          }
          footer={
            <span>
              Zero client passwords, bearer tokens, or source-table credentials are transmitted or
              rendered.
            </span>
          }
        >
          <DataTable
            caption="Connected NTRIP client sessions"
            columns={clientColumns}
            rows={sessionRows}
            rowKey={(c) => c.client_id}
            loading={isInitialLoading}
            errorMessage={snapshot.clients.errorMessage}
            emptyMessage="0 active NTRIP client sessions"
            defaultSortKey="id"
          />
        </Panel>
      </div>

      {/* Five-Dimension Health & Security Boundary */}
      <Panel
        indexTag="NT-03"
        title="Five-Dimension Caster Health & Security Boundary"
        subtitle="Explicit separation of transport health from scientific operational readiness"
        headingId="ntrip-health-dimensions"
        actions={<StatusBadge state="BLOCKED" label="127.0.0.1 LOOPBACK ONLY" />}
      >
        {healthDimensions.length > 0 ? (
          <div className="mc-scada-matrix mc-scada-matrix--5" role="list" aria-label="Caster five-dimension health">
            {healthDimensions.map(([dim, rawVal]) => {
              const state = classifySubsystemStatus(rawVal);
              return (
                <div
                  key={dim}
                  className={`mc-scada-cell mc-scada-cell--${state.toLowerCase()}`}
                  role="listitem"
                >
                  <div className="mc-scada-cell-head">
                    <span className="mc-scada-name mc-mono">{dim}</span>
                    <StatusBadge state={state} />
                  </div>
                  <div className="mc-scada-token mc-mono">{rawVal ?? "UNKNOWN"}</div>
                </div>
              );
            })}
          </div>
        ) : (
          <p className="mc-inspector-empty mc-mono">
            Five-dimension caster health: NOT AVAILABLE
          </p>
        )}

        <InfoCallout
          title="Zero-Credential & Read-Only Boundary"
          message="This NTRIP view is strictly read-only. No caster credentials, Basic Auth headers, external NTRIP caster hosts, or mountpoint mutation controls are exposed."
        />
      </Panel>

      <HistoricalReplayPanel
        replay={snapshot.replay.data}
        loading={isInitialLoading}
        errorMessage={snapshot.replay.errorMessage}
      />
    </>
  );
}
