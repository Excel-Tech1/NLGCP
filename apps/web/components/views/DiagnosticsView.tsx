"use client";

import { useMemo, useState } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import type { DiagnosticFaultEvent, EndpointResult } from "../../lib/api/types";
import {
  formatCount,
  formatLatencyMs,
  formatUtcTimeShort,
  formatValue,
} from "../../lib/format";
import { SubsystemHealthMatrix } from "../overview/SubsystemHealthMatrix";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

type SeverityFilter = "ALL" | "FAULT" | "WARN";

function getFaultSeverity(ev: DiagnosticFaultEvent): "FAULT" | "WARN" {
  const token = `${ev.event_type} ${ev.reason_code}`.toUpperCase();
  if (
    token.includes("CRC") ||
    token.includes("AUTH") ||
    token.includes("REJECT") ||
    token.includes("ERROR") ||
    token.includes("401") ||
    token.includes("405")
  ) {
    return "FAULT";
  }
  return "WARN";
}

interface EndpointProbeRow {
  key: string;
  endpoint: string;
  result: EndpointResult<unknown>;
}

export function DiagnosticsView() {
  const { snapshot, apiState, isInitialLoading } = useTelemetry();
  const health = snapshot.health.data;
  const diagnostics = snapshot.diagnostics.data;
  const errors = snapshot.errors.data;
  const casterStatus = snapshot.casterStatus.data;

  const [severityFilter, setSeverityFilter] = useState<SeverityFilter>("ALL");
  const [eventTypeFilter, setEventTypeFilter] = useState<string>("ALL");
  const [search, setSearch] = useState<string>("");

  const probeRows = useMemo<ReadonlyArray<EndpointProbeRow>>(
    () => [
      { key: "liveness", endpoint: snapshot.liveness.endpoint, result: snapshot.liveness },
      { key: "health", endpoint: snapshot.health.endpoint, result: snapshot.health },
      { key: "stations", endpoint: snapshot.stations.endpoint, result: snapshot.stations },
      { key: "engine", endpoint: snapshot.engine.endpoint, result: snapshot.engine },
      { key: "rtcm", endpoint: snapshot.rtcm.endpoint, result: snapshot.rtcm },
      { key: "casterStatus", endpoint: snapshot.casterStatus.endpoint, result: snapshot.casterStatus },
      { key: "mountpoints", endpoint: snapshot.mountpoints.endpoint, result: snapshot.mountpoints },
      { key: "clients", endpoint: snapshot.clients.endpoint, result: snapshot.clients },
      { key: "diagnostics", endpoint: snapshot.diagnostics.endpoint, result: snapshot.diagnostics },
      { key: "errors", endpoint: snapshot.errors.endpoint, result: snapshot.errors },
      { key: "readiness", endpoint: snapshot.readiness.endpoint, result: snapshot.readiness },
      { key: "replay", endpoint: snapshot.replay.endpoint, result: snapshot.replay },
      { key: "processing", endpoint: snapshot.processing.endpoint, result: snapshot.processing },
    ],
    [snapshot],
  );

  const probeColumns = useMemo<ReadonlyArray<DataTableColumn<EndpointProbeRow>>>(
    () => [
      {
        key: "endpoint",
        header: "Control-Plane Endpoint",
        mono: true,
        sortValue: (r) => r.endpoint,
        render: (r) => <code>{r.endpoint}</code>,
      },
      {
        key: "state",
        header: "Probe",
        sortValue: (r) => (r.result.ok ? "OK" : r.result.errorKind ?? "ERR"),
        status: (r) => (r.result.ok ? "HEALTHY" : r.result.errorKind ? "UNAVAILABLE" : "UNKNOWN"),
        render: (r) => (r.result.ok ? "OK" : (r.result.errorKind ?? "PENDING").toUpperCase()),
      },
      {
        key: "http",
        header: "HTTP",
        mono: true,
        align: "right",
        sortValue: (r) => r.result.statusCode ?? -1,
        render: (r) => (r.result.statusCode !== null ? String(r.result.statusCode) : "—"),
      },
      {
        key: "rtt",
        header: "Client RTT",
        mono: true,
        align: "right",
        sortValue: (r) => r.result.latencyMs ?? 999999,
        render: (r) => formatLatencyMs(r.result.latencyMs),
      },
      {
        key: "fetched",
        header: "Polled UTC",
        mono: true,
        render: (r) => formatUtcTimeShort(r.result.fetchedAtUtc),
      },
    ],
    [],
  );

  const allEvents = useMemo(() => (errors?.events ?? []).slice().reverse(), [errors]);

  const distinctEventTypes = useMemo(
    () => Array.from(new Set(allEvents.map((e) => e.event_type))).sort(),
    [allEvents],
  );

  const filteredEvents = useMemo(() => {
    const q = search.trim().toLowerCase();
    return allEvents.filter((ev) => {
      const sev = getFaultSeverity(ev);
      if (severityFilter !== "ALL" && sev !== severityFilter) {
        return false;
      }
      if (eventTypeFilter !== "ALL" && ev.event_type !== eventTypeFilter) {
        return false;
      }
      if (!q) {
        return true;
      }
      return (
        ev.event_type.toLowerCase().includes(q) ||
        ev.reason_code.toLowerCase().includes(q) ||
        ev.detail.toLowerCase().includes(q)
      );
    });
  }, [allEvents, eventTypeFilter, search, severityFilter]);

  const faultColumns = useMemo<ReadonlyArray<DataTableColumn<DiagnosticFaultEvent>>>(
    () => [
      {
        key: "utc",
        header: "Timestamp (UTC)",
        mono: true,
        sortValue: (e) => e.timestamp_utc,
        render: (e) => <code>{formatUtcTimeShort(e.timestamp_utc)}</code>,
      },
      {
        key: "sev",
        header: "Severity",
        sortValue: (e) => getFaultSeverity(e),
        render: (e) => {
          const sev = getFaultSeverity(e);
          return (
            <StatusBadge
              state={sev === "FAULT" ? "UNAVAILABLE" : "DEGRADED"}
              label={sev}
            />
          );
        },
      },
      {
        key: "type",
        header: "Event Type",
        mono: true,
        sortValue: (e) => e.event_type,
        render: (e) => e.event_type,
      },
      {
        key: "reason",
        header: "Reason Code",
        mono: true,
        sortValue: (e) => e.reason_code,
        render: (e) => <code>{e.reason_code}</code>,
      },
      {
        key: "detail",
        header: "Redacted Detail",
        render: (e) => formatValue(e.detail, "—"),
      },
    ],
    [],
  );

  const bus = health?.event_bus_stats;
  const sec = diagnostics?.security_findings_summary;

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`Diagnostics API unreachable at ${snapshot.apiBaseUrl}/api/v1/diagnostics`}
          message="All endpoint probes reflect observed failure states. No backend health or fault logs are fabricated."
        />
      ) : null}

      {/* Full 9-Subsystem Health Matrix (reused verbatim for guaranteed consistency) */}
      <SubsystemHealthMatrix snapshot={snapshot} />

      {/* Middle Split: Observed API Probe Telemetry + Pipeline/EventBus/Security Diagnostics */}
      <div className="mc-grid-2">
        <Panel
          indexTag="DG-01"
          title="Observed Control-Plane Endpoint Probes (11 Polled)"
          subtitle="Real browser fetch status and observed client round-trip latency — zero fabricated server metrics"
          headingId="diag-api-probes"
          actions={
            <span className="mc-header-meta mc-mono">
              {snapshot.endpointSuccessCount}/{snapshot.endpointTotalCount} OK · MEDIAN{" "}
              {formatLatencyMs(snapshot.medianApiLatencyMs)}
            </span>
          }
        >
          <DataTable
            caption="Observed API endpoint probe health and latency"
            columns={probeColumns}
            rows={probeRows}
            rowKey={(r) => r.key}
            loading={isInitialLoading}
            emptyMessage="No probes executed"
            defaultSortKey="endpoint"
          />
        </Panel>

        <Panel
          indexTag="DG-02"
          title="Event Bus, Pipeline Fault Visibility & Security Register"
          subtitle="Explicit reporting of monitored vs. unexposed subsystem failure domains"
          headingId="diag-pipeline-summary"
          actions={
            <StatusBadge
              state={classifySubsystemStatus(diagnostics?.control_plane_health)}
              label={`CP: ${formatValue(diagnostics?.control_plane_health, "UNKNOWN")}`}
            />
          }
        >
          <KeyValueGrid
            items={[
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
                key: "bus",
                label: "In-Process Event Bus (Pub / Ret / Evict / Err)",
                value: bus
                  ? `${formatCount(bus.published_total)} / ${formatCount(bus.retained)} (max ${formatCount(
                      bus.max_retained,
                    )}) / ${formatCount(bus.evicted_total)} / ${formatCount(
                      bus.handler_errors_total,
                    )}`
                  : "DETACHED (not wired in standalone API)",
                mono: true,
              },
              {
                key: "sec_findings",
                label: "Phase 15 Security Findings Register",
                value: sec ? (
                  <StatusBadge
                    state={sec.open > 0 ? "DEGRADED" : "HEALTHY"}
                    label={`${sec.open} OPEN / ${sec.total} TOTAL`}
                  />
                ) : (
                  "NOT AVAILABLE"
                ),
              },
              {
                key: "ing_fail",
                label: "Ingestion Pipeline Failures",
                value: "NOT EXPOSED BY CURRENT API (Stage B live CORS blocked)",
                mono: true,
              },
              {
                key: "qc_fail",
                label: "Station QC & Continuity Failures",
                value: "UNAVAILABLE (no live station-monitor daemon)",
                mono: true,
              },
              {
                key: "proc_fail",
                label: "Correction Processing Failures",
                value: "NOT EXPOSED BY CURRENT API (see /dashboard/corrections blockers)",
                mono: true,
              },
              {
                key: "caster_err",
                label: "Caster Auth / Conn / CRC / Drop Errors",
                value: casterStatus?.attached
                  ? `${formatCount(casterStatus.failed_auth_attempts)} / ${formatCount(
                      casterStatus.connection_errors,
                    )} / ${formatCount(casterStatus.crc_failures)} / ${formatCount(
                      casterStatus.queue_overflow_drops,
                    )}`
                  : "DETACHED (caster not running)",
                mono: true,
              },
            ]}
          />
        </Panel>
      </div>

      {/* Bottom Full-Width Filterable Redacted Fault & Event Log */}
      <Panel
        indexTag="DG-03"
        title="Redacted System & Caster Fault Log"
        subtitle="Backed by GET /api/v1/diagnostics/errors?limit=50 (bounded 200-item ring buffer · credentials redacted server-side)"
        headingId="diag-fault-log"
        actions={
          <StatusBadge
            state={errors === null ? "UNKNOWN" : errors.count > 0 ? "DEGRADED" : "HEALTHY"}
            label={errors ? `${errors.count} RECORDED` : "UNKNOWN"}
          />
        }
      >
        <div className="mc-toolbar mc-toolbar--inset" role="search" aria-label="Filter redacted fault log">
          <label className="mc-field">
            <span className="mc-field-label">Search</span>
            <input
              type="search"
              className="mc-input"
              placeholder="Event type, reason code, detail..."
              value={search}
              onChange={(ev) => setSearch(ev.target.value)}
            />
          </label>

          <div className="mc-filter-pills" role="group" aria-label="Fault severity filter">
            {(["ALL", "FAULT", "WARN"] as const).map((lvl) => (
              <button
                key={lvl}
                type="button"
                className={`mc-btn mc-btn--compact${severityFilter === lvl ? " mc-btn--accent" : ""}`}
                aria-pressed={severityFilter === lvl}
                onClick={() => setSeverityFilter(lvl)}
              >
                {lvl}
              </button>
            ))}
          </div>

          <label className="mc-field">
            <span className="mc-field-label">Event Type</span>
            <select
              className="mc-select"
              value={eventTypeFilter}
              onChange={(ev) => setEventTypeFilter(ev.target.value)}
            >
              <option value="ALL">All Types ({distinctEventTypes.length})</option>
              {distinctEventTypes.map((et) => (
                <option key={et} value={et}>
                  {et}
                </option>
              ))}
            </select>
          </label>

          <div className="mc-toolbar-meta mc-mono">
            Showing {filteredEvents.length} / {allEvents.length} events
          </div>
        </div>

        <DataTable
          caption="Filterable redacted fault and system event log"
          columns={faultColumns}
          rows={filteredEvents}
          rowKey={(ev, idx) => `${ev.timestamp_utc}-${ev.event_type}-${idx}`}
          loading={isInitialLoading}
          errorMessage={snapshot.errors.errorMessage}
          emptyMessage={
            allEvents.length > 0
              ? "No fault events match current filters"
              : "No redacted fault events recorded in caster ring buffer"
          }
        />
      </Panel>
    </>
  );
}
