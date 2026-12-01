import type { ProvenanceClass } from "../../lib/api/types";
import { StatusPill, type StatusPillVariant } from "./StatusPill";

export interface ProvenanceBadgeProps {
  provenance: ProvenanceClass;
  label?: string;
  title?: string;
}

const PROVENANCE_CONFIG: Record<
  ProvenanceClass,
  { label: string; variant: StatusPillVariant }
> = {
  VERIFIED_ARCHIVE: { label: "VERIFIED ARCHIVE", variant: "info" },
  SYNTHETIC: { label: "SYNTHETIC", variant: "warn" },
  RECORDED_REPLAY: { label: "RECORDED REPLAY", variant: "neutral" },
  LOCAL_LOOPBACK: { label: "LOCAL LOOPBACK", variant: "neutral" },
  LIVE_EXTERNAL: { label: "LIVE EXTERNAL", variant: "ok" },
  RESEARCH_ONLY: { label: "RESEARCH ONLY", variant: "info" },
  UNVERIFIED: { label: "UNVERIFIED", variant: "warn" },
  UNKNOWN: { label: "UNKNOWN SOURCE", variant: "neutral" },
};

export function ProvenanceBadge({ provenance, label, title }: ProvenanceBadgeProps) {
  const cfg = PROVENANCE_CONFIG[provenance];
  return (
    <StatusPill
      variant={cfg.variant}
      label={label ?? cfg.label}
      title={title}
      provenance={provenance}
    />
  );
}
