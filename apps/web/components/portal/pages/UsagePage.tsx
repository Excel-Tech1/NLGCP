"use client";

import { useMemo, useState } from "react";
import { formatBytes } from "../../../lib/format";
import {
  DEMO_REFERENCE_DATE,
  demoRecentActivity,
  demoSessions,
  demoUsageRecords,
} from "../../../lib/portal/demo-data";
import {
  formatDuration,
  formatPortalDate,
  formatPortalDateTime,
  formatSessionResult,
} from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import {
  DemoBanner,
  EmptyState,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
  toneForSessionResult,
} from "../PortalPrimitives";

type RangeFilter = "7" | "30" | "all";

const REFERENCE_END = new Date(`${DEMO_REFERENCE_DATE}T23:59:59.000Z`).getTime();

function withinRange(iso: string, range: RangeFilter): boolean {
  if (range === "all") {
    return true;
  }
  const days = Number(range);
  const cutoff = REFERENCE_END - days * 24 * 60 * 60 * 1000;
  return Date.parse(iso) >= cutoff;
}

export function PortalUsagePage() {
  const [range, setRange] = useState<RangeFilter>("30");
  const [query, setQuery] = useState("");

  const filteredSessions = useMemo(() => {
    const normalized = query.trim().toLowerCase();
    return demoSessions.filter((session) => {
      if (!withinRange(session.startedAt, range)) {
        return false;
      }
      if (!normalized) {
        return true;
      }
      return [session.id, session.mountpoint, session.result, session.errorCode ?? ""]
        .join(" ")
        .toLowerCase()
        .includes(normalized);
    });
  }, [query, range]);

  const totals = useMemo(
    () =>
      filteredSessions.reduce(
        (accumulator, session) => ({
          sessions: accumulator.sessions + 1,
          duration: accumulator.duration + session.durationSeconds,
          bytes: accumulator.bytes + session.bytesTransferred,
          errors:
            accumulator.errors +
            (session.result === "COMPLETED" ? 0 : 1),
        }),
        { sessions: 0, duration: 0, bytes: 0, errors: 0 },
      ),
    [filteredSessions],
  );

  const chartRecords = demoUsageRecords.slice(-7);
  const maxChartDuration = Math.max(
    1,
    ...chartRecords.map((record) => record.durationSeconds),
  );
  const errorSessions = filteredSessions.filter(
    (session) => session.result !== "COMPLETED",
  );
  const connectionEvents = demoRecentActivity.filter(
    (event) => event.kind === "NTRIP_SESSION" || event.kind === "CONNECTION_ERROR",
  );

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Usage & Activity"
        title="Session and usage history"
        description="Inspect demonstration NTRIP sessions, data transfer, and connection outcomes."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>Reference window ends {formatPortalDate(DEMO_REFERENCE_DATE)}</span>
          </>
        }
      />

      <DemoBanner title="No real usage is represented">
        Every session, byte count, duration, and error on this page is synthetic.
        There is no live NTRIP accounting feed in CP-01.
      </DemoBanner>

      <section className="cp-summary-strip" aria-label="Usage summary">
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Sessions</p>
          <p className="cp-summary-value cp-summary-value--number">{totals.sessions}</p>
          <p className="cp-summary-meta">Filtered demonstration records</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Connected time</p>
          <p className="cp-summary-value cp-summary-value--number">
            {formatDuration(totals.duration)}
          </p>
          <p className="cp-summary-meta">Sum of session durations</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Data transferred</p>
          <p className="cp-summary-value cp-summary-value--number">
            {formatBytes(totals.bytes)}
          </p>
          <p className="cp-summary-meta">Demonstration byte counts</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Non-completed sessions</p>
          <p className="cp-summary-value cp-summary-value--number">{totals.errors}</p>
          <p className="cp-summary-meta">Errors or disconnects</p>
        </div>
      </section>

      <Panel
        title="Session history"
        description="Filter by record window or search mountpoint, session, result, and error code."
      >
        <div className="cp-toolbar">
          <div className="cp-search">
            <PortalIcon name="search" size={16} />
            <label className="cp-sr-only" htmlFor="usage-search">
              Search sessions
            </label>
            <input
              id="usage-search"
              type="search"
              value={query}
              onChange={(event) => setQuery(event.target.value)}
              placeholder="Search session, mountpoint, result, error"
            />
          </div>
          <div className="cp-select-wrap">
            <label className="cp-sr-only" htmlFor="usage-range">
              Date range
            </label>
            <select
              id="usage-range"
              value={range}
              onChange={(event) => setRange(event.target.value as RangeFilter)}
            >
              <option value="7">Last 7 demonstration days</option>
              <option value="30">Last 30 demonstration days</option>
              <option value="all">All demonstration records</option>
            </select>
          </div>
        </div>

        {filteredSessions.length === 0 ? (
          <EmptyState
            title="No sessions in this view"
            description="Adjust the search or date range. The underlying records are demonstration data."
            action={
              <button
                type="button"
                className="cp-button cp-button--secondary"
                onClick={() => {
                  setQuery("");
                  setRange("all");
                }}
              >
                Reset filters
              </button>
            }
          />
        ) : (
          <div className="cp-table-wrap">
            <table className="cp-table">
              <thead>
                <tr>
                  <th scope="col">Session</th>
                  <th scope="col">Mountpoint</th>
                  <th scope="col">Started</th>
                  <th scope="col">Ended</th>
                  <th scope="col">Duration</th>
                  <th scope="col">Data</th>
                  <th scope="col">Result</th>
                  <th scope="col">Error</th>
                </tr>
              </thead>
              <tbody>
                {filteredSessions.map((session) => (
                  <tr key={session.id}>
                    <th scope="row" className="cp-mono">
                      {session.id}
                    </th>
                    <td className="cp-mono">{session.mountpoint}</td>
                    <td>{formatPortalDateTime(session.startedAt)}</td>
                    <td>{formatPortalDateTime(session.endedAt)}</td>
                    <td>{formatDuration(session.durationSeconds)}</td>
                    <td>{formatBytes(session.bytesTransferred)}</td>
                    <td>
                      <StatusChip tone={toneForSessionResult(session.result)}>
                        {formatSessionResult(session.result)}
                      </StatusChip>
                    </td>
                    <td className="cp-mono">{session.errorCode ?? "—"}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Panel>

      <div className="cp-usage-grid">
        <Panel
          title="Correction time by demonstration day"
          description="Last seven records in the local usage dataset."
        >
          <div className="cp-chart" aria-label="Demonstration duration by day">
            <div className="cp-chart-plot">
              {chartRecords.map((record) => (
                <div className="cp-chart-column" key={record.date}>
                  <span className="cp-chart-value">
                    {formatDuration(record.durationSeconds)}
                  </span>
                  <span
                    className="cp-chart-bar"
                    style={{
                      height: `${Math.max(
                        record.durationSeconds === 0 ? 2 : 8,
                        (record.durationSeconds / maxChartDuration) * 100,
                      )}%`,
                    }}
                  />
                  <span className="cp-chart-label">
                    {formatPortalDate(record.date).slice(0, 6)}
                  </span>
                </div>
              ))}
            </div>
          </div>
          <p className="cp-panel-note">
            Duration is demonstration data. No chart library or external service is used.
          </p>
        </Panel>

        <Panel
          title="Error history"
          description="Non-completed sessions in the current filter."
        >
          {errorSessions.length === 0 ? (
            <EmptyState
              title="No errors in this view"
              description="The selected demonstration window contains no non-completed sessions."
            />
          ) : (
            <ul className="cp-error-list">
              {errorSessions.map((session) => (
                <li key={session.id}>
                  <div>
                    <p className="cp-mono cp-error-session">{session.id}</p>
                    <p className="cp-error-code cp-mono">{session.errorCode}</p>
                    <p className="cp-muted">{formatPortalDateTime(session.startedAt)}</p>
                  </div>
                  <StatusChip tone={toneForSessionResult(session.result)}>
                    {formatSessionResult(session.result)}
                  </StatusChip>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <Panel
        title="Connection activity"
        description="NTRIP session and connection events represented in the demo activity feed."
      >
        <ul className="cp-timeline">
          {connectionEvents.map((event) => (
            <li key={event.id}>
              <span className="cp-timeline-time cp-mono">
                {formatPortalDateTime(event.occurredAt)}
              </span>
              <div>
                <p className="cp-strong">{event.title}</p>
                <p className="cp-muted">{event.detail}</p>
              </div>
              <ProvenanceTag label={event.provenance} />
            </li>
          ))}
        </ul>
      </Panel>
    </div>
  );
}
