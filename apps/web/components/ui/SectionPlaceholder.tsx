"use client";

import Link from "next/link";
import { InfoCallout } from "./InfoCallout";
import { Panel } from "./Panel";
import { ProvenanceBadge } from "./ProvenanceBadge";
import { StatusBadge } from "./StatusBadge";
import { useTelemetry } from "../shell/TelemetryProvider";

export interface SectionPlaceholderProps {
  title: string;
  route: string;
  stage: string;
  summary: string;
  backedEndpoints: ReadonlyArray<string>;
  unavailableNotes: ReadonlyArray<string>;
}

export function SectionPlaceholder({
  title,
  route,
  stage,
  summary,
  backedEndpoints,
  unavailableNotes,
}: SectionPlaceholderProps) {
  const { snapshot, apiState } = useTelemetry();

  return (
    <>
      <InfoCallout
        title={`${title} — Scheduled for ${stage}`}
        message={`This route (${route}) is intentionally marked under development during Stage 13B while the Mission Control shell and Overview dashboard undergo visual review. No fabricated telemetry is rendered.`}
        action={
          <Link href="/dashboard" className="mc-btn mc-btn--accent mc-btn--compact">
            Return to Overview
          </Link>
        }
      />

      <div className="mc-grid-2">
        <Panel
          title="Planned Read-Only Telemetry Scope"
          subtitle={summary}
          headingId="placeholder-scope"
          actions={
            <>
              <StatusBadge state="UNKNOWN" label={`PENDING ${stage}`} />
              <ProvenanceBadge provenance="LOCAL_LOOPBACK" />
            </>
          }
        >
          <p className="mc-panel-subtitle">
            Verified read-only FastAPI endpoints mapped to this view (API status:{" "}
            <strong className="mc-mono">{apiState}</strong>,{" "}
            <span className="mc-mono">
              {snapshot.endpointSuccessCount}/{snapshot.endpointTotalCount}
            </span>{" "}
            responding):
          </p>
          <ul className="mc-placeholder-list">
            {backedEndpoints.map((ep) => (
              <li key={ep}>
                <code>GET {ep}</code>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel
          title="Explicitly Unavailable / Restricted Scope"
          subtitle="Boundaries preserved across all Phase 13 stages"
          headingId="placeholder-boundaries"
          actions={<StatusBadge state="BLOCKED" label="READ-ONLY CONTROL PLANE" />}
        >
          <ul className="mc-placeholder-list">
            {unavailableNotes.map((note) => (
              <li key={note}>{note}</li>
            ))}
          </ul>
        </Panel>
      </div>
    </>
  );
}
