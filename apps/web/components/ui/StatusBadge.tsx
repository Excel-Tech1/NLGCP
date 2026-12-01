import type { SystemState } from "../../lib/api/types";
import { StatusPill, type StatusPillVariant } from "./StatusPill";

export interface StatusBadgeProps {
  state: SystemState;
  label?: string;
  title?: string;
}

const DEFAULT_LABELS: Record<SystemState, string> = {
  HEALTHY: "HEALTHY",
  DEGRADED: "DEGRADED",
  UNAVAILABLE: "UNAVAILABLE",
  BLOCKED: "BLOCKED",
  UNKNOWN: "UNKNOWN",
};

const STATE_VARIANT: Record<SystemState, StatusPillVariant> = {
  HEALTHY: "ok",
  DEGRADED: "warn",
  UNAVAILABLE: "neutral",
  BLOCKED: "err",
  UNKNOWN: "neutral",
};

export function StatusBadge({ state, label, title }: StatusBadgeProps) {
  return (
    <StatusPill
      variant={STATE_VARIANT[state]}
      label={label ?? DEFAULT_LABELS[state]}
      title={title}
      statusState={state}
      dot
    />
  );
}
