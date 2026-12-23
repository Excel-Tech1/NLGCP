"use client";

/** Software Rover: archived-data software-rover evidence ledger (read-only). */

import { API_ENDPOINTS } from "../../lib/api/config";
import { useEndpoint } from "../../lib/api/useEndpoint";
import type { Phase14eStatusResponse, RoverStatusResponse } from "../../lib/api/types";
import { AlertNotice } from "../ui/AlertNotice";
import { KeyValueGrid } from "../ui/KeyValueGrid";
import { Panel } from "../ui/Panel";

export function SoftwareRoverView() {
  const rover = useEndpoint<RoverStatusResponse>(API_ENDPOINTS.roverStatus);
  const phase14e = useEndpoint<Phase14eStatusResponse>(API_ENDPOINTS.phase14eStatus);
  const sw = rover.result?.data?.software_rover;

  return (
    <>
      <AlertNotice
        tone="blocked"
        title="SOFTWARE ROVER — ARCHIVED DATA ONLY"
        message="Results below come from RTKLIB software-rover runs on archived Nigerian data audited against PRIDE PPP-AR truth. They are not physical field validation and carry no operational accuracy claim."
      />
      {!rover.loading && !rover.result?.ok ? (
        <AlertNotice tone="critical" title="ROVER EVIDENCE UNAVAILABLE" message={rover.result?.errorMessage ?? "Request failed"} action={<button type="button" className="mc-btn mc-btn--compact" onClick={rover.refresh}>Retry</button>} />
      ) : null}
      <Panel title="Software-Rover Evidence (Phase 14D/14E)" subtitle={sw ? `${sw.engine} — archived data only` : "Loading…"} indexTag="V-01">
        <KeyValueGrid items={[
          { key: "status", label: "Software rover status", value: sw?.status ?? "UNAVAILABLE" },
          { key: "run", label: "Evidence run", value: sw?.evidence_run ?? "UNAVAILABLE", mono: true },
          { key: "runs", label: "Full-day runs", value: sw ? String(sw.full_day_runs) : "UNAVAILABLE", mono: true },
          { key: "fix", label: "Guard-accepted FIX epochs", value: sw ? String(sw.guard_accepted_fix_epochs) : "UNAVAILABLE", mono: true },
          { key: "escapes", label: "False-fix escapes", value: sw ? String(sw.false_fix_escapes) : "UNAVAILABLE", mono: true },
          { key: "parity", label: "Phase 14D parity H (mm) static / kinematic", value: sw ? `${sw.phase14d_regression_parity_h_mm.static} / ${sw.phase14d_regression_parity_h_mm.kinematic}` : "UNAVAILABLE", mono: true },
        ]} />
      </Panel>
      <Panel title="Physical Rover & Live CORS" subtitle="Hardware-dependent boundaries" indexTag="V-02">
        <KeyValueGrid items={[
          { key: "physical", label: "Physical rover validation", value: rover.result?.data?.physical_rover.status ?? "UNAVAILABLE" },
          { key: "live", label: "Live CORS", value: rover.result?.data?.live_cors ? "CONNECTED" : "BLOCKED_EXTERNAL_ACCESS" },
          { key: "phase14e", label: "Phase 14E status", value: phase14e.result?.data?.status ?? "UNAVAILABLE" },
          { key: "constellations", label: "Phase 14E constellations", value: (phase14e.result?.data?.constellations_active ?? []).join(", ") || "UNAVAILABLE" },
          { key: "approved", label: "Operational approved", value: "FORBIDDEN" },
        ]} />
      </Panel>
    </>
  );
}
