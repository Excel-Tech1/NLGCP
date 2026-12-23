"use client";

import Link from "next/link";
import { useMemo } from "react";
import {
  classifyMountpointProvenance,
  classifySubsystemStatus,
} from "../../lib/api/status";
import type {
  CasterClientsResponse,
  CasterMountpointRecord,
  CasterMountpointsResponse,
  CasterStatusResponse,
} from "../../lib/api/types";
import { formatBytes, formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

export interface NtripActivityPanelProps {
  casterStatus: CasterStatusResponse | null;
  mountpoints: CasterMountpointsResponse | null;
  clients: CasterClientsResponse | null;
  loading?: boolean;
  errorMessage?: string | null;
}

export function NtripActivityPanel({
  casterStatus,
  mountpoints,
  clients,
  loading = false,
  errorMessage = null,
}: NtripActivityPanelProps) {
  const mpRows = useMemo(() => mountpoints?.mountpoints ?? [], [mountpoints]);

  const mpColumns = useMemo<ReadonlyArray<DataTableColumn<CasterMountpointRecord>>>(
    () => [
      {
        key: "name",
        header: "Mountpoint",
        mono: true,
        sortValue: (m) => m.name,
        render: (m) => <code>/{m.name}</code>,
      },
      {
        key: "format",
        header: "Format",
        mono: true,
        render: (m) => `${m.format} (${m.format_details ?? "UNKNOWN"})`,
      },
      {
        key: "system",
        header: "GNSS",
        mono: true,
        render: (m) => m.nav_system,
      },
      {
        key: "source_class",
        header: "Classification",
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
    ],
    [],
  );

  const attached = casterStatus?.attached === true;

  return (
    <Panel
      indexTag="06"
      title="NTRIP Activity"
      subtitle="RTCM & NTRIP loopback caster distribution — Stage A loopback/replay vs. Stage B blocked"
      headingId="sec-ntrip-activity"
      actions={
        <>
          <StatusBadge
            state={classifySubsystemStatus(casterStatus?.caster_status)}
            label={formatValue(casterStatus?.caster_status, "UNKNOWN")}
          />
          <Link href="/dashboard/ntrip" className="mc-btn mc-btn--compact">
            NTRIP
          </Link>
        </>
      }
      footer={
        <span>
          Source: <code>LOCAL_LOOPBACK</code> · External CORS:{" "}
          <code>BLOCKED_EXTERNAL_ACCESS</code> · Last activity:{" "}
          <code>{formatUtcTimeShort(casterStatus?.last_stream_activity_utc)}</code> · Zero
          credentials exposed.
        </span>
      }
    >
      <div className="mc-mini-strip" aria-label="NTRIP caster telemetry counters">
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Bind / Boundary</span>
          <span className="mc-mini-val mc-mono">
            {attached
              ? `${casterStatus.listen_host ?? "127.0.0.1"}:${casterStatus.listen_port ?? "?"}`
              : "127.0.0.1 ONLY"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Active / Auth Clients</span>
          <span className="mc-mini-val mc-mono">
            {attached
              ? `${formatCount(clients?.active_count)} / ${formatCount(
                  casterStatus.authenticated_clients_total,
                )}`
              : clients
                ? `${formatCount(clients.active_count)} (detached)`
                : "N/A"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Bytes In / Out</span>
          <span className="mc-mini-val mc-mono">
            {attached
              ? `${formatBytes(casterStatus.bytes_received)} / ${formatBytes(
                  casterStatus.bytes_transmitted,
                )}`
              : "DETACHED"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Auth / Conn / Drop</span>
          <span className="mc-mini-val mc-mono">
            {attached
              ? `${formatCount(casterStatus.failed_auth_attempts)} / ${formatCount(
                  casterStatus.connection_errors,
                )} / ${formatCount(casterStatus.queue_overflow_drops)}`
              : "N/A"}
          </span>
        </div>
      </div>

      <DataTable
        caption="Registered NTRIP mountpoints and data classification"
        columns={mpColumns}
        rows={mpRows}
        rowKey={(m) => m.name}
        loading={loading}
        errorMessage={errorMessage}
        emptyMessage="NOT AVAILABLE (no loopback caster attached)"
      />
    </Panel>
  );
}
