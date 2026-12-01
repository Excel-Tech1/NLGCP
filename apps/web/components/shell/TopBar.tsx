"use client";

import { usePathname } from "next/navigation";
import {
  formatLatencyMs,
  formatRelativeAge,
  formatUtcClock,
  formatUtcTimeShort,
} from "../../lib/format";
import { StatusBadge } from "../ui/StatusBadge";
import { resolveActiveNavItem } from "./nav-config";
import { useTelemetry } from "./TelemetryProvider";

export interface TopBarProps {
  onOpenMobileMenu: () => void;
  mobileMenuOpen: boolean;
}

export function TopBar({ onOpenMobileMenu, mobileMenuOpen }: TopBarProps) {
  const pathname = usePathname();
  const activeItem = resolveActiveNavItem(pathname);
  const {
    snapshot,
    apiState,
    platformAssessment,
    isRefreshing,
    pollingEnabled,
    isStale,
    nowMs,
    refreshNow,
    togglePolling,
  } = useTelemetry();

  const apiLabel =
    apiState === "HEALTHY"
      ? `API ${snapshot.endpointSuccessCount}/${snapshot.endpointTotalCount} · ${formatLatencyMs(
          snapshot.medianApiLatencyMs,
        )}`
      : apiState === "DEGRADED"
        ? `API ${snapshot.endpointSuccessCount}/${snapshot.endpointTotalCount} PARTIAL`
        : apiState === "UNKNOWN"
          ? "API SYNCING"
          : "API UNAVAILABLE";

  const sysClock = nowMs === null ? "--:--:-- UTC" : formatUtcClock(nowMs);
  const lastApiSync = snapshot.lastSuccessfulApiUpdateUtc
    ? `${formatUtcTimeShort(snapshot.lastSuccessfulApiUpdateUtc)}${
        nowMs !== null ? ` (${formatRelativeAge(snapshot.lastSuccessfulApiUpdateUtc, nowMs)})` : ""
      }`
    : "NOT AVAILABLE";
  const lastData = snapshot.lastDataReceivedUtc
    ? formatUtcTimeShort(snapshot.lastDataReceivedUtc)
    : "NO STREAM DATA";

  const faultCount = snapshot.errors.data?.count ?? null;

  return (
    <header className="mc-topbar">
      <div className="mc-topbar-left">
        <button
          type="button"
          className="mc-mobile-menu-btn"
          onClick={onOpenMobileMenu}
          aria-label="Open navigation menu"
          aria-expanded={mobileMenuOpen}
          aria-controls="mc-sidebar-nav"
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.6"
            aria-hidden="true"
          >
            <path d="M2.5 4.5h11M2.5 8h11M2.5 11.5h11" />
          </svg>
        </button>

        <div className="mc-topbar-title-row">
          <span className="mc-topbar-org">NLGCP OPERATIONS CENTRE</span>
          <span className="mc-topbar-slash" aria-hidden="true">/</span>
          <h1 className="mc-page-title">{activeItem.pageTitle}</h1>
        </div>
      </div>

      <div className="mc-topbar-right">
        <div className="mc-topbar-statuses">
          <StatusBadge
            state={platformAssessment.state}
            label={platformAssessment.label}
            title={platformAssessment.detail}
          />
          <StatusBadge
            state={apiState}
            label={apiLabel}
            title={`Read-only control plane at ${snapshot.apiBaseUrl}`}
          />
          {isStale ? (
            <StatusBadge
              state="DEGRADED"
              label="STALE"
              title="Last successful API update exceeded freshness threshold"
            />
          ) : null}
          {faultCount !== null && faultCount > 0 ? (
            <StatusBadge
              state="DEGRADED"
              label={`${faultCount} FAULTS`}
              title="Redacted fault events present in bounded caster ring buffer"
            />
          ) : null}
        </div>

        <div className="mc-clock-strip" aria-label="Telemetry timestamps">
          <div className="mc-clock-item">
            <span className="mc-clock-label">System Time</span>
            <span className="mc-clock-value">{sysClock}</span>
          </div>
          <div className="mc-clock-item">
            <span className="mc-clock-label">Last API Update</span>
            <span className="mc-clock-value">{lastApiSync}</span>
          </div>
          <div className="mc-clock-item">
            <span className="mc-clock-label">Last Data Received</span>
            <span className="mc-clock-value">{lastData}</span>
          </div>
        </div>

        <div className="mc-topbar-controls">
          <span
            className="mc-auth-pill"
            title="API authentication is deferred to Phase 15 (SEC-02); read-only loopback mode"
          >
            READ-ONLY · NO AUTH (LAB)
          </span>
          <button
            type="button"
            className="mc-btn mc-btn--compact"
            onClick={togglePolling}
            aria-pressed={pollingEnabled}
            title={
              pollingEnabled
                ? "Auto-refresh active (15s visibility-aware); click to pause"
                : "Auto-refresh paused; click to resume"
            }
          >
            {pollingEnabled ? "Auto: 15s" : "Auto: Paused"}
          </button>
          <button
            type="button"
            className="mc-btn mc-btn--accent mc-btn--compact"
            onClick={() => void refreshNow()}
            disabled={isRefreshing}
          >
            {isRefreshing ? "Syncing..." : "Refresh"}
          </button>
        </div>
      </div>
    </header>
  );
}
