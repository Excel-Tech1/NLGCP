"use client";

import Link from "next/link";
import { useMemo } from "react";
import { classifyRtcmFamilyState, classifySubsystemStatus } from "../../lib/api/status";
import type {
  CasterStatusResponse,
  DiagnosticsSummaryResponse,
  RtcmMessageFamilyRecord,
  RtcmStatsResponse,
  ScientificReadinessResponse,
} from "../../lib/api/types";
import { formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { StatusBadge } from "../ui/StatusBadge";

export interface RtcmTelemetryPanelProps {
  rtcm: RtcmStatsResponse | null;
  casterStatus: CasterStatusResponse | null;
  diagnostics: DiagnosticsSummaryResponse | null;
  readiness?: ScientificReadinessResponse | null;
  loading?: boolean;
  errorMessage?: string | null;
}

const RTCM_MATURITY_RANK: Record<string, number> = {
  REAL_INPUT_VALIDATED: 3,
  SYNTHETICALLY_VALIDATED: 2,
  DECLARED: 1,
  SCAFFOLDED: 1,
  BLOCKED: 0,
};

function derivedRtcmMax(
  readiness: ScientificReadinessResponse | null | undefined,
  families: RtcmMessageFamilyRecord[],
): string {
  const gate = readiness?.gates?.phase11_rtcm_registry_max_status;
  if (gate) return gate;
  let best: RtcmMessageFamilyRecord | null = null;
  for (const fam of families) {
    if (!best || (RTCM_MATURITY_RANK[fam.status] ?? 0) > (RTCM_MATURITY_RANK[best.status] ?? 0)) {
      best = fam;
    }
  }
  return best ? best.status : "UNKNOWN";
}

interface RtcmOverviewRow {
  familyId: string;
  msgNumbers: string;
  registryStatus: string;
  observedOnCaster: number | null;
}

export function RtcmTelemetryPanel({
  rtcm,
  casterStatus,
  diagnostics,
  readiness,
  loading = false,
  errorMessage = null,
}: RtcmTelemetryPanelProps) {
  const families = useMemo(() => rtcm?.message_families ?? [], [rtcm]);
  const observedMap = useMemo(
    () => casterStatus?.message_types_observed ?? {},
    [casterStatus],
  );

  const synthCount = families.filter((f) => f.status === "SYNTHETICALLY_VALIDATED").length;
  const declaredCount = families.filter((f) => f.status === "DECLARED").length;

  const tableRows: RtcmOverviewRow[] = useMemo(
    () =>
      families.map((fam: RtcmMessageFamilyRecord) => {
        const observedTotal = casterStatus?.attached
          ? fam.message_numbers.reduce(
              (acc, num) => acc + (observedMap[String(num)] ?? 0),
              0,
            )
          : null;
        return {
          familyId: fam.family_id,
          msgNumbers: fam.message_numbers.join(", "),
          registryStatus: fam.status,
          observedOnCaster: observedTotal,
        };
      }),
    [casterStatus?.attached, families, observedMap],
  );

  const columns = useMemo<ReadonlyArray<DataTableColumn<RtcmOverviewRow>>>(
    () => [
      {
        key: "msg",
        header: "Type",
        mono: true,
        sortValue: (r) => r.msgNumbers,
        render: (r) => <code>{r.msgNumbers}</code>,
      },
      {
        key: "family",
        header: "Message Family",
        mono: true,
        sortValue: (r) => r.familyId,
        render: (r) => r.familyId,
      },
      {
        key: "maturity",
        header: "Registry Maturity",
        sortValue: (r) => r.registryStatus,
        render: (r) => {
          const cls = classifyRtcmFamilyState(r.registryStatus);
          return <StatusBadge state={cls.state} label={cls.label} />;
        },
      },
      {
        key: "observed",
        header: "Streamed",
        mono: true,
        align: "right",
        sortValue: (r) => r.observedOnCaster ?? -1,
        render: (r) =>
          r.observedOnCaster === null ? "DETACHED" : formatCount(r.observedOnCaster),
      },
    ],
    [],
  );

  const frameHealth = diagnostics?.caster_health?.RTCM_FRAME_HEALTH;

  return (
    <Panel
      indexTag="05"
      title="RTCM Telemetry"
      subtitle="Separates Implemented / Synthetically Validated / Generated / Actively Streamed"
      headingId="sec-rtcm-telemetry"
      actions={
        <>
          <span className="mc-header-meta mc-mono">MAX: {derivedRtcmMax(readiness, families)}</span>
          <Link href="/dashboard/rtcm" className="mc-btn mc-btn--compact">
            RTCM Monitor
          </Link>
        </>
      }
      footer={
        <span>
          Last frame activity:{" "}
          <code>{formatUtcTimeShort(casterStatus?.last_stream_activity_utc)}</code> · Frequency:{" "}
          <code>NOT AVAILABLE</code>
        </span>
      }
    >
      <div className="mc-mini-strip" aria-label="RTCM telemetry counters">
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Families (Syn / Dec)</span>
          <span className="mc-mini-val mc-mono">
            {rtcm ? `${synthCount} / ${declaredCount}` : "N/A"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Req / Enc / Blk</span>
          <span className="mc-mini-val mc-mono">
            {rtcm
              ? `${formatCount(rtcm.counters.requests_total)} / ${formatCount(
                  rtcm.counters.frames_encoded_total,
                )} / ${formatCount(rtcm.counters.admission_blocked_total)}`
              : "N/A"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">CRC / Rejected</span>
          <span className="mc-mini-val mc-mono">
            {casterStatus?.attached
              ? `${formatCount(casterStatus.crc_failures)} / ${formatCount(
                  casterStatus.rejected_frames,
                )}`
              : "DETACHED"}
          </span>
        </div>
        <div className="mc-mini-cell">
          <span className="mc-mini-label">Frame Health</span>
          <StatusBadge
            state={classifySubsystemStatus(frameHealth)}
            label={formatValue(frameHealth, "UNKNOWN")}
          />
        </div>
      </div>

      <div className="mc-table-scroll-md">
        <DataTable
          caption="RTCM 3.x message family registry status and caster observation counts"
          columns={columns}
          rows={tableRows}
          rowKey={(r) => r.familyId}
          loading={loading}
          errorMessage={errorMessage}
          emptyMessage="NOT AVAILABLE"
        />
      </div>
    </Panel>
  );
}
