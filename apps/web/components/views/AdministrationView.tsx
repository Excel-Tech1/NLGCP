"use client";

import { useMemo } from "react";
import {
  API_ENDPOINTS,
  API_REQUEST_TIMEOUT_MS,
  API_STALE_THRESHOLD_MS,
} from "../../lib/api/config";
import { classifySubsystemStatus } from "../../lib/api/status";
import { formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { useTelemetry } from "../shell/TelemetryProvider";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { InfoCallout } from "../ui/InfoCallout";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

interface EndpointManifestRow {
  method: "GET";
  path: string;
  scope: string;
  mode: "POLLED" | "ON-DEMAND";
  statusLabel: string;
  statusState: "HEALTHY" | "UNAVAILABLE" | "UNKNOWN";
}

export function AdministrationView() {
  const { snapshot, pollIntervalMs } = useTelemetry();
  const liveness = snapshot.liveness.data;
  const health = snapshot.health.data;
  const stations = snapshot.stations.data;
  const engine = snapshot.engine.data;
  const casterStatus = snapshot.casterStatus.data;
  const diagnostics = snapshot.diagnostics.data;
  const errors = snapshot.errors.data;
  const readiness = snapshot.readiness.data;

  const sec = diagnostics?.security_findings_summary ?? readiness?.security_findings;
  const gateCount = Object.keys(readiness?.gates ?? {}).length;

  const manifestRows = useMemo<ReadonlyArray<EndpointManifestRow>>(() => {
    const polled = (
      path: string,
      scope: string,
      ok: boolean,
      statusCode: number | null,
    ): EndpointManifestRow => ({
      method: "GET",
      path,
      scope,
      mode: "POLLED",
      statusLabel: ok
        ? `HTTP ${statusCode ?? 200}`
        : statusCode !== null
          ? `HTTP ${statusCode}`
          : "UNAVAILABLE",
      statusState: ok ? "HEALTHY" : snapshot.lastAttemptUtc ? "UNAVAILABLE" : "UNKNOWN",
    });

    return [
      polled(API_ENDPOINTS.liveness, "Control-plane process liveness", snapshot.liveness.ok, snapshot.liveness.statusCode),
      polled(API_ENDPOINTS.healthSummary, "Aggregate health & bus summary", snapshot.health.ok, snapshot.health.statusCode),
      polled(API_ENDPOINTS.stations, "B-04 reference station catalogue", snapshot.stations.ok, snapshot.stations.statusCode),
      {
        method: "GET",
        path: "/api/v1/stations/{station_id}",
        scope: "Per-station epoch & provenance detail",
        mode: "ON-DEMAND",
        statusLabel: "ON-DEMAND",
        statusState: "UNKNOWN",
      },
      polled(API_ENDPOINTS.engineStatus, "Correction policy & fail-closed blockers", snapshot.engine.ok, snapshot.engine.statusCode),
      polled(API_ENDPOINTS.rtcmStats, "RTCM message registry & generation counters", snapshot.rtcm.ok, snapshot.rtcm.statusCode),
      polled(API_ENDPOINTS.casterStatus, "NTRIP loopback caster status & metrics", snapshot.casterStatus.ok, snapshot.casterStatus.statusCode),
      polled(API_ENDPOINTS.casterClients, "Active loopback client sessions", snapshot.clients.ok, snapshot.clients.statusCode),
      polled(API_ENDPOINTS.casterMountpoints, "Registered loopback mountpoints", snapshot.mountpoints.ok, snapshot.mountpoints.statusCode),
      polled(API_ENDPOINTS.diagnostics, "5-dimension health & security register", snapshot.diagnostics.ok, snapshot.diagnostics.statusCode),
      polled(API_ENDPOINTS.diagnosticsErrors(50), "Bounded redacted fault ring buffer", snapshot.errors.ok, snapshot.errors.statusCode),
      polled(API_ENDPOINTS.scientificReadiness, "Scientific readiness gates & policy notice", snapshot.readiness.ok, snapshot.readiness.statusCode),
      polled(API_ENDPOINTS.replayStatus, "Historical RTCM replay orchestrator status", snapshot.replay.ok, snapshot.replay.statusCode),
      polled(API_ENDPOINTS.processingStatus, "GNSS raw processing & RTCM generation status", snapshot.processing.ok, snapshot.processing.statusCode),
    ];
  }, [snapshot]);

  const manifestColumns = useMemo<ReadonlyArray<DataTableColumn<EndpointManifestRow>>>(
    () => [
      {
        key: "method",
        header: "Method",
        mono: true,
        render: (r) => <StatusBadge state="HEALTHY" label={r.method} />,
      },
      {
        key: "path",
        header: "Verified API Route",
        mono: true,
        sortValue: (r) => r.path,
        render: (r) => <code>{r.path}</code>,
      },
      {
        key: "scope",
        header: "Read-Only Telemetry Scope",
        render: (r) => r.scope,
      },
      {
        key: "mode",
        header: "Access Mode",
        mono: true,
        render: (r) => r.mode,
      },
      {
        key: "observed",
        header: "Observed",
        render: (r) => <StatusBadge state={r.statusState} label={r.statusLabel} />,
      },
    ],
    [],
  );

  return (
    <>
      <InfoCallout
        title="READ-ONLY · NO AUTH (LAB) — Zero Mutation Controls Permitted"
        message="Administration exposes verified read-only system, API, policy, access-control, and audit governance metadata on 127.0.0.1 loopback. No write endpoints, credential forms, service restart switches, or operational approval controls exist."
      />

      {/* Row 1: Application/API Config + Processing/Database/Service Config */}
      <div className="mc-grid-2">
        <Panel
          indexTag="AD-01"
          title="Application & Control-Plane API Configuration"
          subtitle="Frontend build identity and read-only HTTP transport configuration"
          headingId="admin-app-config"
          actions={<StatusBadge state="DEGRADED" label="READ-ONLY · LAB" />}
        >
          <KeyValueGrid
            items={[
              {
                key: "web_pkg",
                label: "Operations Centre Web Package",
                value: "@nlgcp/web v0.1.0 (Next.js 16 · Read-Only UI)",
                mono: true,
              },
              {
                key: "api_service",
                label: "Backend Control-Plane Service",
                value: formatValue(health?.service ?? liveness?.service, "nlgcp-api (UNREACHABLE)"),
                mono: true,
              },
              {
                key: "api_url",
                label: "Configured Control-Plane Base URL",
                value: snapshot.apiBaseUrl,
                mono: true,
              },
              {
                key: "http_policy",
                label: "HTTP Request Contract",
                value: "GET ONLY · Accept: application/json · credentials=omit",
                mono: true,
              },
              {
                key: "poll_cfg",
                label: "Poll / Timeout / Stale Threshold",
                value: `${Math.round(pollIntervalMs / 1000)}s / ${Math.round(
                  API_REQUEST_TIMEOUT_MS / 1000,
                )}s / ${Math.round(API_STALE_THRESHOLD_MS / 1000)}s`,
                mono: true,
              },
              {
                key: "backend_env",
                label: "Backend Host OS / Runtime Build SHA",
                value: "NOT EXPOSED BY CURRENT API",
                mono: true,
              },
            ]}
          />
        </Panel>

        <Panel
          indexTag="AD-02"
          title="Processing, Database & Service Configuration"
          subtitle="Read-only operational policy and infrastructure attachment state"
          headingId="admin-service-config"
          actions={
            <StatusBadge
              state="BLOCKED"
              label={formatValue(casterStatus?.network_boundary, "127.0.0.1_LOOPBACK_ONLY")}
            />
          }
        >
          <KeyValueGrid
            items={[
              {
                key: "decision_policy",
                label: "Correction Decision Policy",
                value: `${formatValue(engine?.decision_policy_version, "v1.0")} · BEST=${formatValue(
                  engine?.phase6_operational_spatial_default,
                  "ZERO",
                )} · ${formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY")}`,
                mono: true,
              },
              {
                key: "plane_sep",
                label: "Control / Correction Plane Separation",
                value:
                  health === null
                    ? "UNKNOWN"
                    : health.control_plane_separated_from_correction_plane
                      ? "ENFORCED (SEPARATED)"
                      : "UNVERIFIED",
                mono: true,
              },
              {
                key: "db_status",
                label: "PostgreSQL / PostGIS Status",
                value: (
                  <StatusBadge
                    state={classifySubsystemStatus(health?.database_status)}
                    label={formatValue(health?.database_status, "UNKNOWN")}
                  />
                ),
              },
              {
                key: "nats_status",
                label: "NATS JetStream Status",
                value: (
                  <StatusBadge
                    state={classifySubsystemStatus(health?.nats_status)}
                    label={formatValue(health?.nats_status, "UNKNOWN")}
                  />
                ),
              },
              {
                key: "redis_status",
                label: "Redis Cache Status",
                value: <StatusBadge state="UNKNOWN" label="UNKNOWN (NOT MONITORED)" />,
              },
              {
                key: "db_dsn",
                label: "Database DSN / Pool / Secret Env",
                value: "NOT EXPOSED BY CURRENT API (redacted)",
                mono: true,
              },
            ]}
          />
        </Panel>
      </div>

      {/* Row 2: Access Control & Security Posture + Audit & Scientific Governance */}
      <div className="mc-grid-2">
        <Panel
          indexTag="AD-03"
          title="Access Control & Security Posture"
          subtitle="Explicit Phase 15 security gate and loopback lab access boundaries"
          headingId="admin-access-control"
          actions={
            sec ? (
              <StatusBadge
                state={sec.open > 0 ? "DEGRADED" : "HEALTHY"}
                label={`SEC FINDINGS: ${sec.open}/${sec.total} OPEN`}
              />
            ) : (
              <StatusBadge state="UNKNOWN" label="SEC REGISTER: UNKNOWN" />
            )
          }
        >
          <KeyValueGrid
            items={[
              {
                key: "auth_mode",
                label: "Authentication Mode",
                value: "READ-ONLY · NO AUTH (LAB) — loopback access only (SEC-02 open)",
                mono: true,
              },
              {
                key: "rbac",
                label: "RBAC / User Roles / Sessions",
                value: "NOT IMPLEMENTED (deferred to post-lab auth phase)",
                mono: true,
              },
              {
                key: "cors",
                label: "CORS Policy",
                value: "GET only · http://{127.0.0.1,localhost}:{3000,13000} · Accept header only",
                mono: true,
              },
              {
                key: "public_net",
                label: "Public Internet / TLS Exposure",
                value: "FORBIDDEN (127.0.0.1 loopback only)",
                mono: true,
              },
              {
                key: "live_cors",
                label: "External Live CORS Credentials",
                value: (
                  <StatusBadge
                    state={classifySubsystemStatus(stations?.live_cors_ingestion_status)}
                    label={formatValue(
                      stations?.live_cors_ingestion_status,
                      "BLOCKED_NO_AUTHORIZED_LIVE_CREDENTIALS",
                    )}
                  />
                ),
              },
              {
                key: "secret_policy",
                label: "Credential & Secret Hygiene",
                value: "Zero secrets stored, requested, or rendered in frontend",
                mono: true,
              },
            ]}
          />
        </Panel>

        <Panel
          indexTag="AD-04"
          title="Audit Information & Scientific Governance"
          subtitle="Bounded fault buffer, readiness gates, and fail-closed approval status"
          headingId="admin-audit"
          actions={<StatusBadge state="BLOCKED" label="OPERATIONAL APPROVAL: FORBIDDEN" />}
        >
          <KeyValueGrid
            items={[
              {
                key: "fault_ring",
                label: "Redacted Caster Fault Ring Buffer",
                value: errors
                  ? `${formatCount(errors.count)} entries currently returned (limit=${errors.limit}, cap=200)`
                  : "NOT AVAILABLE",
                mono: true,
              },
              {
                key: "pg_audit",
                label: "Persistent PostgreSQL Audit Log",
                value: "NOT EXPOSED BY CURRENT API",
                mono: true,
              },
              {
                key: "sci_valid",
                label: "Control-Plane Scientific Validity",
                value: formatValue(health?.scientific_validity, "NOT_ASSESSED"),
                mono: true,
              },
              {
                key: "readiness_gates",
                label: "Scientific Readiness Gates Tracked",
                value: readiness
                  ? `${formatCount(gateCount)} gates · classification=${readiness.operational_classification}`
                  : "NOT AVAILABLE",
                mono: true,
              },
              {
                key: "last_sync",
                label: "Last Control-Plane Sync (UTC)",
                value: formatUtcTimeShort(snapshot.lastSuccessfulApiUpdateUtc),
                mono: true,
              },
              {
                key: "mutations",
                label: "Write / Control Actions Available",
                value: "0 (STRICTLY READ-ONLY CONTROL PLANE)",
                mono: true,
              },
            ]}
          />
        </Panel>
      </div>

      {/* Bottom Reference Table: Authoritative 12 Read-Only API Endpoints */}
      <Panel
        indexTag="AD-05"
        title="Verified Read-Only Control-Plane Endpoint Manifest (12 Routes)"
        subtitle="Complete authoritative inventory of FastAPI GET endpoints bound by the Operations Centre"
        headingId="admin-endpoint-manifest"
        actions={<span className="mc-header-meta mc-mono">0 WRITE ENDPOINTS</span>}
      >
        <DataTable
          caption="Verified read-only FastAPI control-plane endpoints"
          columns={manifestColumns}
          rows={manifestRows}
          rowKey={(r) => r.path}
          defaultSortKey="path"
        />
      </Panel>
    </>
  );
}
