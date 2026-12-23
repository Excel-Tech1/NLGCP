import type { ReactNode } from "react";

export type StatusPillVariant = "ok" | "warn" | "err" | "info" | "neutral";

export interface StatusPillProps {
  variant: StatusPillVariant;
  label: ReactNode;
  dot?: boolean;
  title?: string;
  statusState?: string;
  provenance?: string;
}

export function StatusPill({
  variant,
  label,
  dot = false,
  title,
  statusState,
  provenance,
}: StatusPillProps) {
  return (
    <span
      className={`mc-status-pill mc-status-pill--${variant}`}
      title={title}
      data-status-state={statusState}
      data-provenance={provenance}
    >
      {dot ? <span className="mc-status-pill__dot" aria-hidden="true" /> : null}
      <span>{label}</span>
    </span>
  );
}
