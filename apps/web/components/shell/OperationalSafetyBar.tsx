"use client";

import { formatValue } from "../../lib/format";
import { useTelemetry } from "./TelemetryProvider";

export function OperationalSafetyBar() {
  const { snapshot } = useTelemetry();
  const engine = snapshot.engine.data;
  const health = snapshot.health.data;
  const readiness = snapshot.readiness.data;

  // Policy annunciator: these are governance invariants, displayed as
  // constants and overridden by backend-asserted values when present.
  // (Sourced-data panels instead show UNAVAILABLE when the backend is silent.)
  const phase6 = formatValue(engine?.phase6_operational_spatial_default, "ZERO");
  const phase7 = formatValue(engine?.phase7_operational_vrs_mode, "VRS_GEOMETRY_ONLY");
  const phase11 = formatValue(
    readiness?.gates?.phase11_rtcm_registry_max_status,
    "SYNTHETICALLY_VALIDATED",
  );
  const sciValidity = formatValue(health?.scientific_validity, "NOT_ASSESSED");

  return (
    <div className="mc-safety-bar" role="status" aria-label="Operational safety restrictions">
      <div className="mc-safety-primary">
        <span className="mc-safety-indicator" aria-hidden="true" />
        <span className="mc-safety-flag">OPERATIONAL APPROVAL: FORBIDDEN</span>
        <span className="mc-safety-sep" aria-hidden="true">|</span>
        <span className="mc-safety-note">Observability &amp; Research Control Plane Only</span>
      </div>
      <div className="mc-safety-gates mc-mono">
        <span>
          ATMOS <code>BEST = {phase6}</code>
        </span>
        <span className="mc-safety-sep" aria-hidden="true">·</span>
        <span>
          VRS <code>{phase7}</code>
        </span>
        <span className="mc-safety-sep" aria-hidden="true">·</span>
        <span>
          RTCM MAX <code>{phase11}</code>
        </span>
        <span className="mc-safety-sep" aria-hidden="true">·</span>
        <span>
          VALIDITY <code>{sciValidity}</code>
        </span>
      </div>
    </div>
  );
}
