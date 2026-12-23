"use client";

import { useState } from "react";
import { GnssNetworkMap } from "../components/map/GnssNetworkMap";
import { CapabilityOverviewPanel } from "../components/overview/CapabilityOverviewPanel";
import { CorrectionSummaryPanel } from "../components/overview/CorrectionSummaryPanel";
import { PlatformStatusPanel } from "../components/overview/PlatformStatusPanel";
import { GnssProcessingPanel } from "../components/overview/GnssProcessingPanel";
import { HistoricalReplayPanel } from "../components/overview/HistoricalReplayPanel";
import { NtripActivityPanel } from "../components/overview/NtripActivityPanel";
import { RecentEventsPanel } from "../components/overview/RecentEventsPanel";
import { RuntimeNetworkPanel } from "../components/overview/RuntimeNetworkPanel";
import { RtcmTelemetryPanel } from "../components/overview/RtcmTelemetryPanel";
import { StationInspectorPanel } from "../components/overview/StationInspectorPanel";
import { StationSummaryPanel } from "../components/overview/StationSummaryPanel";
import { SubsystemHealthMatrix } from "../components/overview/SubsystemHealthMatrix";
import { useTelemetry } from "../components/shell/TelemetryProvider";
import { AlertNotice } from "../components/ui/AlertNotice";
import { classifySubsystemStatus } from "../lib/api/status";
import type { SystemState } from "../lib/api/types";
import { formatCount } from "../lib/format";

interface StripReadout {
  id: string;
  label: string;
  value: string;
  unavailable?: boolean;
  meta: string;
  state: SystemState;
}

export default function OpsDashboard() {
  const { snapshot, apiState, isInitialLoading, isRefreshing, refreshNow } = useTelemetry();
  const [selectedStationId, setSelectedStationId] = useState<string | null>(null);

  const health = snapshot.health.data;
  const stations = snapshot.stations.data;
  const engine = snapshot.engine.data;
  const rtcm = snapshot.rtcm.data;
  const casterStatus = snapshot.casterStatus.data;
  const mountpoints = snapshot.mountpoints.data;
  const clients = snapshot.clients.data;
  const diagnostics = snapshot.diagnostics.data;
  const errors = snapshot.errors.data;
  const readiness = snapshot.readiness.data;

  const stationRows = stations?.stations ?? [];
  const connectedCount = stationRows.filter((s) => s.live_stream_connected).length;
  const offlineCount = stationRows.length - connectedCount;
  const partialUnverifiedCount = stationRows.filter((s) =>
    s.epochs.some(
      (e) =>
        !e.truth_ready || (e.verification_status ?? "").trim().toUpperCase() === "UNVERIFIED",
    ),
  ).length;
  const mountpointCount = mountpoints?.mountpoints.length ?? null;

  const stripItems: StripReadout[] = [
    {
      id: "registered",
      label: "Stations (Cat)",
      value: stations ? formatCount(stations.count) : "N/A",
      unavailable: !stations,
      meta: stations ? "B-04 Archive" : "Awaiting API",
      state: stations ? (stations.count > 0 ? "HEALTHY" : "DEGRADED") : "UNKNOWN",
    },
    {
      id: "connected",
      label: "Live Streams",
      value: stations ? formatCount(connectedCount) : "N/A",
      unavailable: !stations,
      meta: stations ? "Stage B Blocked" : "Unknown",
      state: classifySubsystemStatus(stations?.live_cors_ingestion_status),
    },
    {
      id: "observing",
      label: "Observing",
      value: "N/A",
      unavailable: true,
      meta: "No Live Daemon",
      state: "UNAVAILABLE",
    },
    {
      id: "offline",
      label: "Disconnected",
      value: stations ? formatCount(offlineCount) : "N/A",
      unavailable: !stations,
      meta: stations ? `${partialUnverifiedCount} partial epoch` : "Unknown",
      state: stations ? (offlineCount > 0 ? "DEGRADED" : "HEALTHY") : "UNKNOWN",
    },
    {
      id: "mountpoints",
      label: "Mountpoints",
      value: mountpointCount !== null ? formatCount(mountpointCount) : "N/A",
      unavailable: mountpointCount === null,
      meta: mountpoints?.attached ? "127.0.0.1 Caster" : "Caster Detached",
      state: mountpoints?.attached
        ? mountpointCount !== null && mountpointCount > 0
          ? classifySubsystemStatus(casterStatus?.caster_status)
          : "DEGRADED"
        : "UNAVAILABLE",
    },
    {
      id: "clients",
      label: "NTRIP Clients",
      value: clients ? formatCount(clients.active_count) : "N/A",
      unavailable: !clients,
      meta: casterStatus?.attached ? "Active Loopback" : "Loopback Idle",
      state:
        casterStatus?.attached && clients && clients.active_count === 0
          ? "DEGRADED"
          : classifySubsystemStatus(casterStatus?.caster_status),
    },
    {
      id: "rtcm_frames",
      label: "RTCM Streamed",
      value: casterStatus?.attached
        ? formatCount(casterStatus.rtcm_frames_transmitted)
        : "N/A",
      unavailable: !casterStatus?.attached,
      meta: rtcm ? `${formatCount(rtcm.counters.frames_encoded_total)} encoded` : "No Counters",
      state: casterStatus?.attached
        ? (casterStatus.crc_failures ?? 0) > 0 || (casterStatus.rtcm_frames_transmitted ?? 0) === 0
          ? "DEGRADED"
          : "HEALTHY"
        : "UNAVAILABLE",
    },
    {
      id: "security",
      label: "Sec Gate (P15)",
      value: diagnostics?.security_findings_summary
        ? `${diagnostics.security_findings_summary.open}/${diagnostics.security_findings_summary.total}`
        : "N/A",
      unavailable: !diagnostics?.security_findings_summary,
      meta: "Open Findings",
      state: diagnostics?.security_findings_summary
        ? diagnostics.security_findings_summary.open > 0
          ? "BLOCKED"
          : "HEALTHY"
        : "UNKNOWN",
    },
  ];

  const apiUnreachable = apiState === "UNAVAILABLE";
  const apiPartial = apiState === "DEGRADED";

  return (
    <>
      {apiUnreachable ? (
        <AlertNotice
          tone="critical"
          title={`Control-plane API unreachable at ${snapshot.apiBaseUrl}`}
          message="Displaying explicit NOT AVAILABLE / UNKNOWN states across all subsystems. Zero fabricated telemetry or station coordinates are rendered."
          action={
            <button
              type="button"
              className="mc-btn mc-btn--compact"
              onClick={() => void refreshNow()}
              disabled={isRefreshing}
            >
              Retry
            </button>
          }
        />
      ) : apiPartial ? (
        <AlertNotice
          tone="warning"
          title="Partial control-plane telemetry response"
          message={`${snapshot.endpointSuccessCount} of ${snapshot.endpointTotalCount} read-only endpoints succeeded. Unavailable endpoints remain explicitly marked NOT AVAILABLE.`}
        />
      ) : null}

      {/* ZONE 2A: Compact Edge-to-Edge Network Telemetry Instrument Bar */}
      <section className="mc-telemetry-bar" aria-label="Network telemetry summary">
        {stripItems.map((item) => (
          <div
            key={item.id}
            className={`mc-telemetry-cell mc-telemetry-cell--${item.state.toLowerCase()}`}
          >
            <div className="mc-telemetry-top">
              <span className="mc-telemetry-label">{item.label}</span>
              <span
                className={`mc-led mc-led--${item.state.toLowerCase()}`}
                title={item.state}
                aria-hidden="true"
              />
            </div>
            <div
              className={`mc-telemetry-value mc-mono${
                item.unavailable ? " mc-telemetry-value--na" : ""
              }`}
            >
              {item.value}
            </div>
            <div className="mc-telemetry-meta">{item.meta}</div>
          </div>
        ))}
      </section>

      {/* ZONE 2B: Primary Monitoring Workspace — Prominent Nigeria Map + Docked Station Rail */}
      <section className="mc-primary-workspace" aria-label="Primary geospatial monitoring workspace">
        <GnssNetworkMap
          stations={stationRows}
          liveCorsStatus={stations?.live_cors_ingestion_status}
          selectedStationId={selectedStationId}
          onSelectStation={setSelectedStationId}
          loading={isInitialLoading}
          errorMessage={snapshot.stations.errorMessage}
        />

        <div className="mc-primary-rail">
          <StationInspectorPanel
            stations={stationRows}
            selectedStationId={selectedStationId}
          />
          <StationSummaryPanel
            stationsData={stations}
            selectedStationId={selectedStationId}
            onSelectStation={setSelectedStationId}
            loading={isInitialLoading}
            errorMessage={snapshot.stations.errorMessage}
          />
        </div>
      </section>

      {/* ZONE 3: Platform truth first (MC-03 fix: status/capability precede
          lab research detail so the 10-second answer is not buried) */}
      <PlatformStatusPanel snapshot={snapshot} />
      <CapabilityOverviewPanel
        readiness={readiness}
        casterStatus={casterStatus}
        archiveDatasetCount={
          snapshot.replay.data ? snapshot.replay.data.available_datasets.length : null
        }
      />

      <SubsystemHealthMatrix snapshot={snapshot} />
      <RuntimeNetworkPanel snapshot={snapshot} />

      {/* ZONE 4: Historical Replay & GNSS Processing Telemetry (lab/research) */}
      <HistoricalReplayPanel
        replay={snapshot.replay.data}
        loading={isInitialLoading}
        errorMessage={snapshot.replay.errorMessage}
      />
      <GnssProcessingPanel
        processing={snapshot.processing.data}
        loading={isInitialLoading}
        errorMessage={snapshot.processing.errorMessage}
      />

      <div className="mc-grid-2">
        <CorrectionSummaryPanel engine={engine} readiness={readiness} />
        <RtcmTelemetryPanel
          rtcm={rtcm}
          casterStatus={casterStatus}
          diagnostics={diagnostics}
          readiness={readiness}
          loading={isInitialLoading}
          errorMessage={snapshot.rtcm.errorMessage}
        />
      </div>

      <div className="mc-grid-2">
        <NtripActivityPanel
          casterStatus={casterStatus}
          mountpoints={mountpoints}
          clients={clients}
          loading={isInitialLoading}
          errorMessage={snapshot.mountpoints.errorMessage}
        />
        <RecentEventsPanel
          errors={errors}
          diagnostics={diagnostics}
          health={health}
          loading={isInitialLoading}
          errorMessage={snapshot.errors.errorMessage}
        />
      </div>
    </>
  );
}
