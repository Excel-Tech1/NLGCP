"use client";

import { useMemo, useState } from "react";
import { classifyRtcmFamilyState, classifySubsystemStatus } from "../../lib/api/status";
import type { RtcmMessageFamilyRecord } from "../../lib/api/types";
import { formatCount, formatUtcTimeShort, formatValue } from "../../lib/format";
import { useTelemetry } from "../shell/TelemetryProvider";
import { AlertNotice } from "../ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../ui/DataTable";
import { Panel } from "../ui/Panel";
import { ProvenanceBadge } from "../ui/ProvenanceBadge";
import { StatusBadge } from "../ui/StatusBadge";

type RtcmCategory = "ALL" | "STATION" | "EPHEMERIS" | "MSM4" | "PROPRIETARY";
type MaturityFilter = "ALL" | "SYNTHETICALLY_VALIDATED" | "DECLARED";

/** Baseline RTCM 3.x message numbers required for operations visibility. */
const REQUIRED_RTCM_MESSAGES: ReadonlyArray<{
  num: number;
  fallbackFamily: string;
  fallbackDesc: string;
}> = [
  { num: 1005, fallbackFamily: "MT1005_STATION_ARP", fallbackDesc: "Stationary RTK Reference Station ARP" },
  { num: 1006, fallbackFamily: "MT1006_STATION_ARP_HEIGHT", fallbackDesc: "Stationary RTK ARP with Antenna Height" },
  { num: 1007, fallbackFamily: "MT1007_ANTENNA_DESCRIPTOR", fallbackDesc: "Antenna Descriptor" },
  { num: 1008, fallbackFamily: "MT1008_ANTENNA_SERIAL", fallbackDesc: "Antenna Descriptor & Serial Number" },
  { num: 1020, fallbackFamily: "MT1020_GLONASS_EPHEMERIS", fallbackDesc: "GLONASS Ephemerides" },
  { num: 1033, fallbackFamily: "MT1033_RECEIVER_ANTENNA", fallbackDesc: "Receiver & Antenna Descriptors" },
  { num: 1074, fallbackFamily: "MT1074_GPS_MSM4", fallbackDesc: "GPS MSM4 Observations" },
  { num: 1084, fallbackFamily: "MT1084_GLONASS_MSM4", fallbackDesc: "GLONASS MSM4 Observations" },
  { num: 1094, fallbackFamily: "MT1094_GALILEO_MSM4", fallbackDesc: "Galileo MSM4 Observations" },
  { num: 1230, fallbackFamily: "MT1230_GLONASS_CODE_PHASE_BIAS", fallbackDesc: "GLONASS L1/L2 Code-Phase Biases" },
];

function getRtcmCategory(msgNum: number): Exclude<RtcmCategory, "ALL"> {
  if (msgNum === 1005 || msgNum === 1006 || msgNum === 1007 || msgNum === 1008 || msgNum === 1033) {
    return "STATION";
  }
  if (msgNum === 1020 || msgNum === 1230) {
    return "EPHEMERIS";
  }
  if (msgNum === 1074 || msgNum === 1084 || msgNum === 1094 || msgNum === 1124) {
    return "MSM4";
  }
  return "PROPRIETARY";
}

interface RtcmLifecycleRow {
  msgNumber: number;
  category: Exclude<RtcmCategory, "ALL">;
  familyId: string;
  description: string;
  declaredInRegistry: boolean;
  encoderKey: string | null;
  maturityStatus: string;
  definitionProvenance: string;
  streamedCount: number | null;
  sourceRecord: RtcmMessageFamilyRecord | null;
}

export function RtcmMonitorView() {
  const { snapshot, apiState, isInitialLoading } = useTelemetry();
  const rtcm = snapshot.rtcm.data;
  const casterStatus = snapshot.casterStatus.data;
  const diagnostics = snapshot.diagnostics.data;
  const readiness = snapshot.readiness.data;

  const [category, setCategory] = useState<RtcmCategory>("ALL");
  const [maturity, setMaturity] = useState<MaturityFilter>("ALL");
  const [search, setSearch] = useState("");
  const [selectedMsg, setSelectedMsg] = useState<number>(1005);

  const observedMap = useMemo(
    () => casterStatus?.message_types_observed ?? {},
    [casterStatus],
  );
  const casterAttached = casterStatus?.attached === true;

  const allRows = useMemo<RtcmLifecycleRow[]>(() => {
    const byMsg = new Map<number, RtcmLifecycleRow>();
    const families = rtcm?.message_families ?? [];

    for (const fam of families) {
      for (const num of fam.message_numbers) {
        byMsg.set(num, {
          msgNumber: num,
          category: getRtcmCategory(num),
          familyId: fam.family_id,
          description: fam.description,
          declaredInRegistry: true,
          encoderKey: fam.encoder_key,
          maturityStatus: fam.status,
          definitionProvenance: fam.definition_provenance,
          streamedCount: casterAttached ? (observedMap[String(num)] ?? 0) : null,
          sourceRecord: fam,
        });
      }
    }

    // Ensure baseline 10 message numbers are explicitly represented even if API is unreachable.
    for (const req of REQUIRED_RTCM_MESSAGES) {
      if (!byMsg.has(req.num)) {
        byMsg.set(req.num, {
          msgNumber: req.num,
          category: getRtcmCategory(req.num),
          familyId: req.fallbackFamily,
          description: req.fallbackDesc,
          declaredInRegistry: false,
          encoderKey: null,
          maturityStatus: "UNKNOWN",
          definitionProvenance: "NOT REPORTED BY API",
          streamedCount: casterAttached ? (observedMap[String(req.num)] ?? 0) : null,
          sourceRecord: null,
        });
      }
    }

    return Array.from(byMsg.values()).sort((a, b) => a.msgNumber - b.msgNumber);
  }, [casterAttached, observedMap, rtcm]);

  const filteredRows = useMemo(() => {
    const q = search.trim().toLowerCase();
    return allRows.filter((row) => {
      if (category !== "ALL" && row.category !== category) {
        return false;
      }
      if (maturity !== "ALL" && row.maturityStatus !== maturity) {
        return false;
      }
      if (!q) {
        return true;
      }
      return (
        String(row.msgNumber).includes(q) ||
        row.familyId.toLowerCase().includes(q) ||
        row.description.toLowerCase().includes(q) ||
        (row.encoderKey ?? "").toLowerCase().includes(q)
      );
    });
  }, [allRows, category, maturity, search]);

  const inspectedRow = useMemo(
    () =>
      allRows.find((r) => r.msgNumber === selectedMsg) ??
      filteredRows[0] ??
      allRows[0] ??
      null,
    [allRows, filteredRows, selectedMsg],
  );

  const synthCount = (rtcm?.message_families ?? []).filter(
    (f) => f.status === "SYNTHETICALLY_VALIDATED",
  ).length;
  const declaredOnlyCount = (rtcm?.message_families ?? []).filter(
    (f) => f.status === "DECLARED",
  ).length;
  const frameHealth = diagnostics?.caster_health?.RTCM_FRAME_HEALTH;
  const maxRegistryStatus =
    readiness?.gates?.phase11_rtcm_registry_max_status ?? "SYNTHETICALLY_VALIDATED";

  const inspectedMsgNumber = inspectedRow?.msgNumber ?? null;
  const totalEncodedFrames = rtcm?.counters.frames_encoded_total ?? null;

  const columns = useMemo<ReadonlyArray<DataTableColumn<RtcmLifecycleRow>>>(
    () => [
      {
        key: "msg",
        header: "MT #",
        mono: true,
        sortValue: (r) => r.msgNumber,
        render: (r) => (
          <button
            type="button"
            className="mc-roster-btn"
            aria-pressed={r.msgNumber === inspectedMsgNumber}
            onClick={() => setSelectedMsg(r.msgNumber)}
          >
            {r.msgNumber}
          </button>
        ),
      },
      {
        key: "family",
        header: "Family / Description",
        sortValue: (r) => r.familyId,
        render: (r) => (
          <div>
            <div className="mc-mono">{r.familyId}</div>
            <div className="mc-panel-subtitle">{r.description}</div>
          </div>
        ),
      },
      {
        key: "declared",
        header: "1. Declared",
        mono: true,
        sortValue: (r) => (r.declaredInRegistry ? 1 : 0),
        render: (r) =>
          r.declaredInRegistry ? (
            <StatusBadge state="HEALTHY" label="DECLARED" />
          ) : (
            <StatusBadge state="UNKNOWN" label="UNREPORTED" />
          ),
      },
      {
        key: "encoder",
        header: "2. Implemented",
        mono: true,
        sortValue: (r) => (r.encoderKey ? 1 : 0),
        render: (r) =>
          r.encoderKey ? (
            <span className="mc-mono">{r.encoderKey}</span>
          ) : (
            <span className="mc-text-muted">NO ENCODER</span>
          ),
      },
      {
        key: "maturity",
        header: "3. Validation",
        sortValue: (r) => r.maturityStatus,
        render: (r) => {
          const cls = classifyRtcmFamilyState(r.maturityStatus);
          return <StatusBadge state={cls.state} label={cls.label} />;
        },
      },
      {
        key: "generated",
        header: "4. Generated",
        mono: true,
        render: (r) =>
          r.encoderKey ? (
            <span className="mc-text-muted">
              AGG ONLY ({formatCount(totalEncodedFrames)})
            </span>
          ) : (
            <span className="mc-text-muted">0 (N/A)</span>
          ),
      },
      {
        key: "recorded",
        header: "5. Recorded / Decoded",
        mono: true,
        render: () => <span className="mc-text-muted">NOT EXPOSED LIVE</span>,
      },
      {
        key: "streamed",
        header: "6. Streamed (Caster)",
        mono: true,
        align: "right",
        sortValue: (r) => r.streamedCount ?? -1,
        render: (r) =>
          r.streamedCount === null ? (
            <span className="mc-text-muted">DETACHED</span>
          ) : (
            formatCount(r.streamedCount)
          ),
      },
    ],
    [inspectedMsgNumber, totalEncodedFrames],
  );

  return (
    <>
      {apiState === "UNAVAILABLE" ? (
        <AlertNotice
          tone="critical"
          title={`RTCM telemetry unreachable at ${snapshot.apiBaseUrl}/api/v1/correction/rtcm/stats`}
          message="Displaying baseline message catalogue with UNKNOWN status. Zero frame counts are fabricated."
        />
      ) : null}

      {/* 6-Cell RTCM Instrument Bar */}
      <section className="mc-telemetry-bar mc-telemetry-bar--6" aria-label="RTCM telemetry counters">
        <div className="mc-telemetry-cell mc-telemetry-cell--degraded">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Max Registry Gate</span>
            <span className="mc-led mc-led--degraded" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--compact mc-mono">
            {maxRegistryStatus}
          </div>
          <div className="mc-telemetry-meta">Phase 11 cap (non-operational)</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--healthy">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Families (Syn / Dec)</span>
            <span className="mc-led mc-led--healthy" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {rtcm ? `${synthCount} / ${declaredOnlyCount}` : "N/A"}
          </div>
          <div className="mc-telemetry-meta">
            {rtcm ? `${rtcm.message_families.length} registry entries` : "API unavailable"}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Req / Encoded</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {rtcm
              ? `${formatCount(rtcm.counters.requests_total)} / ${formatCount(
                  rtcm.counters.frames_encoded_total,
                )}`
              : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Aggregate generation counters</div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--blocked">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Admission Blocked</span>
            <span className="mc-led mc-led--blocked" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {rtcm ? formatCount(rtcm.counters.admission_blocked_total) : "N/A"}
          </div>
          <div className="mc-telemetry-meta">Fail-closed policy rejections</div>
        </div>

        <div
          className={`mc-telemetry-cell mc-telemetry-cell--${
            casterAttached
              ? (casterStatus?.crc_failures ?? 0) > 0
                ? "degraded"
                : "healthy"
              : "unavailable"
          }`}
        >
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">CRC-24Q / Rejected</span>
            <span
              className={`mc-led mc-led--${
                casterAttached
                  ? (casterStatus?.crc_failures ?? 0) > 0
                    ? "degraded"
                    : "healthy"
                  : "unavailable"
              }`}
              aria-hidden="true"
            />
          </div>
          <div className="mc-telemetry-value mc-mono">
            {casterAttached
              ? `${formatCount(casterStatus?.crc_failures)} / ${formatCount(
                  casterStatus?.rejected_frames,
                )}`
              : "DETACHED"}
          </div>
          <div className="mc-telemetry-meta">
            Frame Health: {formatValue(frameHealth, "UNKNOWN")}
          </div>
        </div>

        <div className="mc-telemetry-cell mc-telemetry-cell--unknown">
          <div className="mc-telemetry-top">
            <span className="mc-telemetry-label">Message Frequency</span>
            <span className="mc-led mc-led--unknown" aria-hidden="true" />
          </div>
          <div className="mc-telemetry-value mc-telemetry-value--na mc-mono">NOT AVAILABLE</div>
          <div className="mc-telemetry-meta">Cumulative counters only</div>
        </div>
      </section>

      {/* Filter Toolbar */}
      <div className="mc-toolbar" role="search" aria-label="Filter RTCM message families">
        <label className="mc-field">
          <span className="mc-field-label">Search</span>
          <input
            type="search"
            className="mc-input"
            placeholder="MT 1005, MSM4, encoder..."
            value={search}
            onChange={(ev) => setSearch(ev.target.value)}
          />
        </label>

        <div className="mc-filter-pills" role="group" aria-label="RTCM message category">
          {(
            [
              ["ALL", "All Types"],
              ["STATION", "Station / Antenna"],
              ["EPHEMERIS", "Eph / Bias"],
              ["MSM4", "MSM4"],
              ["PROPRIETARY", "4095"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              className={`mc-btn mc-btn--compact${category === key ? " mc-btn--accent" : ""}`}
              aria-pressed={category === key}
              onClick={() => setCategory(key)}
            >
              {label}
            </button>
          ))}
        </div>

        <label className="mc-field">
          <span className="mc-field-label">Maturity</span>
          <select
            className="mc-select"
            value={maturity}
            onChange={(ev) => setMaturity(ev.target.value as MaturityFilter)}
          >
            <option value="ALL">All States</option>
            <option value="SYNTHETICALLY_VALIDATED">Synthetically Validated</option>
            <option value="DECLARED">Declared Only</option>
          </select>
        </label>

        <div className="mc-toolbar-meta mc-mono">
          {filteredRows.length} / {allRows.length} MT types
        </div>
      </div>

      {/* Main Split: 6-Dimension Lifecycle Matrix + Provenance & CRC Rail */}
      <div className="mc-split-wide">
        <Panel
          indexTag="RT-01"
          title="RTCM 3.x Message Lifecycle Matrix"
          subtitle="Explicitly separates Declared · Implemented · Validated · Generated · Recorded/Decoded · Actively Streamed"
          headingId="rtcm-lifecycle-matrix"
          actions={
            <ProvenanceBadge provenance="SYNTHETIC" label="MAX: SYNTHETICALLY VALIDATED" />
          }
          footer={
            <span>
              Sources: <code>GET /api/v1/correction/rtcm/stats</code> &amp;{" "}
              <code>GET /api/v1/caster/status</code>. Per-message generation counters and offline
              B-07 decode logs are not exposed by the live API.
            </span>
          }
        >
          <DataTable
            caption="RTCM 3.x message lifecycle matrix across six verification dimensions"
            columns={columns}
            rows={filteredRows}
            rowKey={(r) => `${r.msgNumber}-${r.familyId}`}
            loading={isInitialLoading}
            errorMessage={snapshot.rtcm.errorMessage}
            emptyMessage="No RTCM message types match current filters"
            defaultSortKey="msg"
          />
        </Panel>

        <div className="mc-primary-rail">
          <Panel
            indexTag="RT-02"
            title="Message Definition & Provenance Inspector"
            subtitle={
              inspectedRow
                ? `RTCM MT${inspectedRow.msgNumber} (${inspectedRow.familyId})`
                : "Select a message number from the matrix"
            }
            headingId="rtcm-inspector"
            actions={
              inspectedRow ? (
                <span className="mc-inspector-id-tag mc-mono">MT{inspectedRow.msgNumber}</span>
              ) : null
            }
          >
            {inspectedRow ? (
              <div className="mc-inspector-readout-grid">
                <div className="mc-readout-row">
                  <span className="mc-readout-key">MESSAGE NUMBER</span>
                  <span className="mc-readout-val mc-mono">RTCM {inspectedRow.msgNumber}</span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">FAMILY ID</span>
                  <span className="mc-readout-val mc-mono">{inspectedRow.familyId}</span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">DESCRIPTION</span>
                  <span className="mc-readout-val">{inspectedRow.description}</span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">ENCODER KEY</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedRow.encoderKey ?? "NONE (DECLARED ONLY)"}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">MATURITY STATE</span>
                  <StatusBadge
                    state={classifyRtcmFamilyState(inspectedRow.maturityStatus).state}
                    label={classifyRtcmFamilyState(inspectedRow.maturityStatus).label}
                  />
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">DEFINITION PROVENANCE</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedRow.definitionProvenance}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">ACTIVELY STREAMED</span>
                  <span className="mc-readout-val mc-mono">
                    {inspectedRow.streamedCount === null
                      ? "DETACHED (caster not running)"
                      : `${formatCount(inspectedRow.streamedCount)} frames`}
                  </span>
                </div>
                <div className="mc-readout-row">
                  <span className="mc-readout-key">OPERATIONAL APPROVAL</span>
                  <StatusBadge state="BLOCKED" label="FORBIDDEN" />
                </div>
              </div>
            ) : (
              <p className="mc-inspector-empty mc-mono">NOT AVAILABLE</p>
            )}
          </Panel>

          <Panel
            indexTag="RT-03"
            title="CRC-24Q & Frame Continuity Status"
            subtitle="Live transport integrity from attached loopback caster"
            headingId="rtcm-crc-panel"
            actions={
              <StatusBadge
                state={classifySubsystemStatus(frameHealth)}
                label={formatValue(frameHealth, "UNKNOWN")}
              />
            }
          >
            <div className="mc-inspector-readout-grid">
              <div className="mc-readout-row">
                <span className="mc-readout-key">CRC-24Q FAILURES</span>
                <span className="mc-readout-val mc-mono">
                  {casterAttached ? formatCount(casterStatus?.crc_failures) : "DETACHED"}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">REJECTED FRAMES</span>
                <span className="mc-readout-val mc-mono">
                  {casterAttached ? formatCount(casterStatus?.rejected_frames) : "DETACHED"}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">QUEUE OVERFLOW DROPS</span>
                <span className="mc-readout-val mc-mono">
                  {casterAttached ? formatCount(casterStatus?.queue_overflow_drops) : "DETACHED"}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">FRAMES RX / TX</span>
                <span className="mc-readout-val mc-mono">
                  {casterAttached
                    ? `${formatCount(casterStatus?.rtcm_frames_received)} / ${formatCount(
                        casterStatus?.rtcm_frames_transmitted,
                      )}`
                    : "DETACHED"}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">LAST STREAM ACTIVITY</span>
                <span className="mc-readout-val mc-mono">
                  {formatUtcTimeShort(casterStatus?.last_stream_activity_utc)}
                </span>
              </div>
              <div className="mc-readout-row">
                <span className="mc-readout-key">LIVE FRAME RATE (HZ)</span>
                <span className="mc-readout-val mc-mono mc-text-muted">NOT AVAILABLE</span>
              </div>
            </div>
          </Panel>
        </div>
      </div>
    </>
  );
}
