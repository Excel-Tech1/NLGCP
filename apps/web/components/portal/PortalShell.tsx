"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import {
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { demoCustomer, demoOrganisation } from "../../lib/portal/demo-data";
import { formatInitials, formatPortalDateTime } from "../../lib/portal/format";
import { PortalIcon } from "./PortalIcon";
import {
  getPortalNavItem,
  isPortalNavItemActive,
  PORTAL_NAV_ITEMS,
} from "./nav-config";
import { useDemoPortal } from "./PortalDemoProvider";
import { ProvenanceTag } from "./PortalPrimitives";

export function PortalShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const {
    notifications,
    markAllNotificationsRead,
    markNotificationRead,
  } = useDemoPortal();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [profileOpen, setProfileOpen] = useState(false);
  const menusRef = useRef<HTMLDivElement>(null);
  const section = getPortalNavItem(pathname);
  const unreadCount = notifications.filter((notification) => !notification.read).length;

  useEffect(() => {
    if (!mobileOpen) {
      return;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setMobileOpen(false);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [mobileOpen]);

  useEffect(() => {
    if (!notificationsOpen && !profileOpen) {
      return;
    }
    const onPointerDown = (event: PointerEvent) => {
      if (menusRef.current && !menusRef.current.contains(event.target as Node)) {
        setNotificationsOpen(false);
        setProfileOpen(false);
      }
    };
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setNotificationsOpen(false);
        setProfileOpen(false);
      }
    };
    document.addEventListener("pointerdown", onPointerDown);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("pointerdown", onPointerDown);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [notificationsOpen, profileOpen]);

  return (
    <div className="cp-root">
      <a href="#portal-main" className="cp-skip-link">
        Skip to portal content
      </a>

      <div className="cp-app">
        <div
          className={`cp-drawer-backdrop${mobileOpen ? " cp-drawer-backdrop--visible" : ""}`}
          onClick={() => setMobileOpen(false)}
          aria-hidden="true"
        />

        <aside
          id="portal-sidebar"
          className={`cp-sidebar${mobileOpen ? " cp-sidebar--open" : ""}`}
          aria-label="Customer portal navigation"
        >
          <div className="cp-sidebar-brand">
            <span className="cp-brand-mark" aria-hidden="true">
              <svg viewBox="0 0 32 32" width="28" height="28">
                <rect x="1" y="1" width="30" height="30" rx="3" fill="none" stroke="currentColor" />
                <path d="M8 22 16 8l8 14M11 18h10" fill="none" stroke="currentColor" strokeWidth="1.3" />
                <circle cx="16" cy="8" r="1.6" fill="currentColor" />
              </svg>
            </span>
            <span className="cp-brand-copy">
              <span className="cp-brand-name">NLGCP</span>
              <span className="cp-brand-subtitle">Customer Portal</span>
            </span>
          </div>

          <nav className="cp-nav" aria-label="Customer portal sections">
            <p className="cp-nav-label">Services</p>
            {PORTAL_NAV_ITEMS.map((item) => {
              const active = isPortalNavItemActive(item, pathname);
              return (
                <Link
                  key={item.id}
                  href={item.href}
                  className={`cp-nav-item${active ? " cp-nav-item--active" : ""}`}
                  aria-current={active ? "page" : undefined}
                  onClick={() => {
                    setMobileOpen(false);
                    setNotificationsOpen(false);
                    setProfileOpen(false);
                  }}
                >
                  <span className="cp-nav-icon">
                    <PortalIcon name={item.icon} size={17} />
                  </span>
                  <span className="cp-nav-copy">
                    <span className="cp-nav-text">{item.label}</span>
                    <span className="cp-nav-description">{item.description}</span>
                  </span>
                </Link>
              );
            })}
          </nav>

          <div className="cp-sidebar-footer">
            <div className="cp-sidebar-status">
              <span className="cp-sidebar-status-dot" aria-hidden="true" />
              <span>Prototype environment</span>
            </div>
            <p>No production authentication, billing, or NTRIP provisioning.</p>
            <ProvenanceTag label="DEMO DATA" />
          </div>
        </aside>

        <div className="cp-viewport">
          <header className="cp-topbar" aria-label="Customer portal header">
            <div className="cp-topbar-left">
              <button
                type="button"
                className="cp-icon-button cp-mobile-menu"
                onClick={() => setMobileOpen((current) => !current)}
                aria-label={mobileOpen ? "Close navigation" : "Open navigation"}
                aria-expanded={mobileOpen}
                aria-controls="portal-sidebar"
              >
                <PortalIcon name={mobileOpen ? "close" : "menu"} size={19} />
              </button>
              <div className="cp-breadcrumb" aria-label="Breadcrumb">
                <span>Customer Portal</span>
                <span className="cp-breadcrumb-separator" aria-hidden="true">
                  /
                </span>
                <span className="cp-breadcrumb-current">{section.label}</span>
              </div>
            </div>

            <div className="cp-topbar-right" ref={menusRef}>
              <Link
                className="cp-help-link"
                href="/portal/support"
                onClick={() => {
                  setNotificationsOpen(false);
                  setProfileOpen(false);
                }}
              >
                <PortalIcon name="help" size={16} />
                <span>Help</span>
              </Link>

              <div className="cp-popover-wrap">
                <button
                  type="button"
                  className="cp-icon-button cp-bell-button"
                  onClick={() => {
                    setNotificationsOpen((current) => !current);
                    setProfileOpen(false);
                  }}
                  aria-label={`Notifications${unreadCount ? `, ${unreadCount} unread` : ""}`}
                  aria-expanded={notificationsOpen}
                  aria-haspopup="dialog"
                >
                  <PortalIcon name="bell" size={18} />
                  {unreadCount ? (
                    <span className="cp-bell-count" aria-hidden="true">
                      {unreadCount}
                    </span>
                  ) : null}
                </button>
                {notificationsOpen ? (
                  <div
                    className="cp-popover cp-notifications-popover"
                    role="dialog"
                    aria-label="Notifications"
                  >
                    <div className="cp-popover-header">
                      <div>
                        <p className="cp-popover-title">Notifications</p>
                        <p className="cp-popover-subtitle">
                          Demonstration notices only
                        </p>
                      </div>
                      <button
                        type="button"
                        className="cp-text-button"
                        onClick={markAllNotificationsRead}
                        disabled={unreadCount === 0}
                      >
                        Mark all read
                      </button>
                    </div>
                    <ul className="cp-notification-list">
                      {notifications.map((notification) => (
                        <li
                          className={`cp-notification${notification.read ? "" : " cp-notification--unread"}`}
                          key={notification.id}
                        >
                          <div className="cp-notification-heading">
                            <span className="cp-notification-title">
                              {notification.title}
                            </span>
                            {notification.read ? null : (
                              <span className="cp-unread-dot" aria-label="Unread" />
                            )}
                          </div>
                          <p className="cp-notification-body">{notification.body}</p>
                          <div className="cp-notification-meta">
                            <span>{formatPortalDateTime(notification.createdAt)}</span>
                            <ProvenanceTag label={notification.provenance} />
                          </div>
                          {notification.read ? null : (
                            <button
                              type="button"
                              className="cp-text-button cp-notification-read"
                              onClick={() => markNotificationRead(notification.id)}
                            >
                              Mark read
                            </button>
                          )}
                        </li>
                      ))}
                    </ul>
                  </div>
                ) : null}
              </div>

              <div className="cp-popover-wrap">
                <button
                  type="button"
                  className="cp-profile-button"
                  onClick={() => {
                    setProfileOpen((current) => !current);
                    setNotificationsOpen(false);
                  }}
                  aria-expanded={profileOpen}
                  aria-haspopup="menu"
                >
                  <span className="cp-avatar" aria-hidden="true">
                    {formatInitials(demoCustomer.fullName)}
                  </span>
                  <span className="cp-profile-copy">
                    <span className="cp-profile-name">{demoCustomer.fullName}</span>
                    <span className="cp-profile-org">{demoOrganisation.name}</span>
                  </span>
                  <PortalIcon name="chevron-down" size={14} />
                </button>
                {profileOpen ? (
                  <div className="cp-popover cp-profile-popover" role="menu">
                    <div className="cp-profile-menu-heading">
                      <span>{demoCustomer.email}</span>
                      <ProvenanceTag label="DEMO DATA" />
                    </div>
                    <Link
                      href="/portal/settings"
                      role="menuitem"
                      onClick={() => setProfileOpen(false)}
                    >
                      <PortalIcon name="settings" size={16} />
                      Account settings
                    </Link>
                    <Link
                      href="/portal/support"
                      role="menuitem"
                      onClick={() => setProfileOpen(false)}
                    >
                      <PortalIcon name="support" size={16} />
                      Support centre
                    </Link>
                    <Link
                      href="/login"
                      role="menuitem"
                      onClick={() => setProfileOpen(false)}
                    >
                      <PortalIcon name="logout" size={16} />
                      Exit prototype
                    </Link>
                  </div>
                ) : null}
              </div>
            </div>
          </header>

          <main id="portal-main" className="cp-main">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
