import type { SystemState } from "../../lib/api/types";
import { StatusBadge } from "./StatusBadge";

export interface KpiTileProps {
  label: string;
  value: string | number | null | undefined;
  meta?: string;
  status?: SystemState;
  statusLabel?: string;
  unavailableText?: string;
}

export function KpiTile({
  label,
  value,
  meta,
  status,
  statusLabel,
  unavailableText = "NOT AVAILABLE",
}: KpiTileProps) {
  const isMissing = value === null || value === undefined || value === "";
  const rendered = isMissing ? unavailableText : String(value);

  return (
    <div className="mc-kpi">
      <div className="mc-kpi-header">
        <span className="mc-kpi-label">{label}</span>
        {status ? <StatusBadge state={status} label={statusLabel} /> : null}
      </div>
      <div className={`mc-kpi-value${isMissing ? " mc-kpi-value--unavailable" : ""}`}>
        {rendered}
      </div>
      {meta ? <span className="mc-kpi-meta">{meta}</span> : null}
    </div>
  );
}
