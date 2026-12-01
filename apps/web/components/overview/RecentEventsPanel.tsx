"use client";

import Link from "next/link";
import { useMemo } from "react";
import { classifySubsystemStatus } from "../../lib/api/status";
import type {
  DiagnosticFaultEvent,
  DiagnosticsErrorsResponse,
  DiagnosticsSummaryResponse,
  HealthSummaryResponse,
} from "../../lib/api/types";
import { formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

export interface RecentEventsPanelProps {
  errors: DiagnosticsErrorsResponse | null;
  diagnostics: DiagnosticsSummaryResponse | null;
  health: HealthSummaryResponse | null;
  loading?: boolean;
  errorMessage?: string | null;
}

function classifyFaultSeverity(ev: DiagnosticFaultEvent): "UNAVAILABLE" | "DEGRADED" {
  const token = `${ev.event_type} ${ev.reason_code}`.toUpperCase();
  if (
    token.includes("CRC") ||
    token.includes("AUTH") ||
    token.includes("REJECT") ||
    token.includes("ERROR") ||
    token.includes("401") ||
    token.includes("405")
  ) {
    return "UNAVAILABLE";
  }
  return "DEGRADED";
}

export function RecentEventsPanel({
  errors,
  diagnostics,
  health,
  loading = false,
  errorMessage = null,
}: RecentEventsPanelProps) {
  const recentRows = useMemo(
    () => (errors?.events ?? []).slice(-12).reverse(),
    [errors],
  );

  const columns = useMemo<ReadonlyArray<DataTableColumn<DiagnosticFaultEvent>>>(
    () => [
      {
        key: "utc",
        header: "UTC",
        mono: true,
        sortValue: (e) => e.timestamp_utc,
        render: (e) => <code>{formatUtcTimeShort(e.timestamp_utc)}</code>,
      },
      {
        key: "severity",
        header: "Lvl",
        render: (e) => {
          const sev = classifyFaultSeverity(e);
          return <StatusBadge state={sev} label={sev === "UNAVAILABLE" ? "FAULT" : "WARN"} />;
        },
      },
      {
        key: "event",
        header: "Event / Reason",
        mono: true,
        sortValue: (e) => e.event_type,
        render: (e) => (
          <div>
            <div>{e.event_type}</div>
            <div className="mc-panel-subtitle mc-mono">{e.reason_code}</div>
          </div>
        ),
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
  const casterHealthEntries = Object.entries(diagnostics?.caster_health ?? {});

  return (
    <Panel
      indexTag="07"
      title="Recent System Events"
      subtitle="Bounded redacted caster fault ring buffer (max 200) & event-bus telemetry — zero fabricated history"
      headingId="sec-recent-events"
      actions={
        <>
          <StatusBadge
            state={errors === null ? "UNKNOWN" : errors.count > 0 ? "DEGRADED" : "HEALTHY"}
            label={errors ? `${errors.count} FAULTS` : "UNKNOWN"}
          />
          <Link href="/dashboard/diagnostics" className="mc-btn mc-btn--compact">
            Diagnostics
          </Link>
        </>
      }
      footer={
        casterHealthEntries.length > 0 ? (
          <div className="mc-dim-ribbon mc-mono" aria-label="Five-dimension caster health">
            {casterHealthEntries.map(([dim, val]) => (
              <span key={dim} className="mc-dim-chip">
                <span className="mc-dim-key">{dim.replace(/_HEALTH$/, "")}:</span>{" "}
                <span className={`mc-dim-val mc-dim-val--${classifySubsystemStatus(val).toLowerCase()}`}>
                  {val ?? "UNKNOWN"}
                </span>
              </span>
            ))}
          </div>
        ) : (
          <span>Five-dimension caster health: NOT AVAILABLE</span>
        )
      }
    >
      <div className="mc-mini-strip mc-mini-strip--3" aria-label="Event bus and security counters">
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Event Bus (Pub / Ret / Err)</span>
          <span className="mc-mini-val mc-mono">
            {bus
              ? `${formatCount(bus.published_total)} / ${formatCount(bus.retained)} / ${formatCount(
                  bus.handler_errors_total,
                )}`
              : "DETACHED"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Security Gate (Phase 15)</span>
          <span className="mc-mini-val mc-mono">
            {sec ? `${formatCount(sec.open)} open / ${formatCount(sec.total)} total` : "N/A"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Control Plane Health</span>
          <StatusBadge
            state={classifySubsystemStatus(diagnostics?.control_plane_health)}
            label={formatValue(diagnostics?.control_plane_health, "UNKNOWN")}
          />
        </div>
      </div>

      <DataTable
        caption="Recent redacted system and caster fault events"
        columns={columns}
        rows={recentRows}
        rowKey={(ev, idx) => `${ev.timestamp_utc}-${ev.event_type}-${idx}`}
        loading={loading}
        errorMessage={errorMessage}
        emptyMessage="No recent redacted fault events recorded in caster ring buffer"
      />
    </Panel>
  );
}
