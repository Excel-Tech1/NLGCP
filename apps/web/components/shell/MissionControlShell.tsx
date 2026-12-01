"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { isNavItemActive, NAV_ITEMS } from "./nav-config";
import { NavIcon } from "./NavIcon";
import { OperationalSafetyBar } from "./OperationalSafetyBar";
import { useTelemetry } from "./TelemetryProvider";
import { TopBar } from "./TopBar";

export interface MissionControlShellProps {
  children: ReactNode;
}

export function MissionControlShell({ children }: MissionControlShellProps) {
  const pathname = usePathname();
  const { snapshot } = useTelemetry();
  const [sidebarCollapsed, setSidebarCollapsed] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  // Close mobile drawer on Escape key.
  useEffect(() => {
    if (!mobileMenuOpen) {
      return;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileMenuOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileMenuOpen]);

  const shellClass = sidebarCollapsed ? "mc-shell mc-shell--collapsed" : "mc-shell";

  return (
    <>
      <a href="#main-content" className="mc-skip-link">
        Skip to main content
      </a>

      <div className={shellClass}>
        <div
          className={`mc-drawer-backdrop${mobileMenuOpen ? " mc-drawer-backdrop--visible" : ""}`}
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />

        <aside
          id="mc-sidebar-nav"
          className={`mc-sidebar${mobileMenuOpen ? " mc-sidebar--mobile-open" : ""}`}
          aria-label="Primary Operations Centre Navigation"
        >
          <div className="mc-sidebar-brand">
            <div className="mc-brand-mark" aria-hidden="true">
              <svg
                width="18"
                height="18"
                viewBox="0 0 18 18"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
              >
                <circle cx="9" cy="9" r="6.5" />
                <circle cx="9" cy="9" r="2.2" />
                <path d="M9 1v2.2M9 14.8V17M1 9h2.2M14.8 9H17" />
              </svg>
            </div>
            <div className="mc-brand-text">
              <span className="mc-brand-code">NLGCP</span>
              <span className="mc-brand-sub">Operations Centre</span>
            </div>
          </div>

          <nav className="mc-nav" aria-label="Mission Control Sections">
            <p className="mc-nav-section-label">Mission Control</p>
            {NAV_ITEMS.map((item) => {
              const active = isNavItemActive(item, pathname);
              return (
                <Link
                  key={item.id}
                  href={item.href}
                  className={`mc-nav-item${active ? " mc-nav-item--active" : ""}`}
                  aria-current={active ? "page" : undefined}
                  title={sidebarCollapsed ? item.label : undefined}
                  onClick={() => setMobileMenuOpen(false)}
                >
                  <span className="mc-nav-icon">
                    <NavIcon id={item.id} />
                  </span>
                  <span className="mc-nav-label">{item.label}</span>
                  {item.stageTag ? (
                    <span className="mc-nav-tag" aria-label={`Scheduled for Stage ${item.stageTag}`}>
                      {item.stageTag}
                    </span>
                  ) : null}
                </Link>
              );
            })}
          </nav>

          <div className="mc-sidebar-footer">
            <div className="mc-sidebar-footer-meta">
              <div className="mc-sidebar-footer-row">
                <span>Boundary</span>
                <span className="mc-mono">127.0.0.1</span>
              </div>
              <div className="mc-sidebar-footer-row">
                <span>API Target</span>
                <span className="mc-mono" title={snapshot.apiBaseUrl}>
                  {snapshot.apiBaseUrl.replace(/^https?:\/\//, "")}
                </span>
              </div>
              <div className="mc-sidebar-footer-row">
                <span>Control Plane</span>
                <span className="mc-mono">READ-ONLY</span>
              </div>
            </div>

            <button
              type="button"
              className="mc-collapse-btn"
              onClick={() => setSidebarCollapsed((prev) => !prev)}
              aria-expanded={!sidebarCollapsed}
              aria-label={sidebarCollapsed ? "Expand sidebar navigation" : "Collapse sidebar navigation"}
            >
              <span aria-hidden="true">{sidebarCollapsed ? "»" : "«"}</span>
              {sidebarCollapsed ? null : <span>Collapse Sidebar</span>}
            </button>
          </div>
        </aside>

        <div className="mc-viewport">
          <TopBar
            onOpenMobileMenu={() => setMobileMenuOpen((prev) => !prev)}
            mobileMenuOpen={mobileMenuOpen}
          />
          <OperationalSafetyBar />
          <main id="main-content" className="mc-main">
            {children}
          </main>
        </div>
      </div>
    </>
  );
}
