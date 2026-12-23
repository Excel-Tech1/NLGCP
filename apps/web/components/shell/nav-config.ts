/**
 * Mission Control 2.0 workspace navigation (MC-02).
 *
 * Seven top-level workspaces. Legacy detailed routes are preserved and map
 * to their parent workspace for highlighting:
 * - GNSS Infrastructure: /dashboard/stations, /dashboard/network
 * - Correction Services: /dashboard/corrections, /dashboard/rtcm, /dashboard/ntrip
 * - Security & Governance: /dashboard/diagnostics, /dashboard/administration
 * - Experiments & Research: /dashboard/rover (software-rover workspace)
 */
export type NavIconId =
  | "overview"
  | "infrastructure"
  | "corrections"
  | "replay"
  | "research"
  | "architecture"
  | "security";

export interface NavItemConfig {
  id: NavIconId;
  label: string;
  href: string;
  breadcrumb: string;
  pageTitle: string;
  stageTag?: string;
}

export const NAV_ITEMS: ReadonlyArray<NavItemConfig> = [
  {
    id: "overview",
    label: "Overview",
    href: "/dashboard",
    breadcrumb: "MC / OVERVIEW",
    pageTitle: "Mission Control Overview",
  },
  {
    id: "infrastructure",
    label: "GNSS Infrastructure",
    href: "/dashboard/infrastructure",
    breadcrumb: "MC / INFRASTRUCTURE",
    pageTitle: "GNSS Infrastructure",
  },
  {
    id: "corrections",
    label: "Correction Services",
    href: "/dashboard/corrections",
    breadcrumb: "MC / CORRECTIONS",
    pageTitle: "Correction Services",
  },
  {
    id: "replay",
    label: "Historical Replay",
    href: "/dashboard/replay",
    breadcrumb: "MC / REPLAY",
    pageTitle: "Historical Data Replay",
  },
  {
    id: "research",
    label: "Experiments & Research",
    href: "/dashboard/experiments",
    breadcrumb: "MC / RESEARCH",
    pageTitle: "Experiments & Research",
  },
  {
    id: "architecture",
    label: "Architecture",
    href: "/dashboard/architecture",
    breadcrumb: "MC / ARCHITECTURE",
    pageTitle: "Architecture",
  },
  {
    id: "security",
    label: "Security & Governance",
    href: "/dashboard/security",
    breadcrumb: "MC / SECURITY",
    pageTitle: "Security & Governance",
  },
];

/** Legacy detailed routes preserved under their MC-2.0 parent workspace. */
const LEGACY_PARENT: Record<string, NavIconId> = {
  "/dashboard/stations": "infrastructure",
  "/dashboard/network": "infrastructure",
  "/dashboard/rtcm": "corrections",
  "/dashboard/ntrip": "corrections",
  "/dashboard/rover": "research",
  "/dashboard/diagnostics": "security",
  "/dashboard/administration": "security",
};

export function workspaceIdForPath(pathname: string | null): NavIconId {
  const current = pathname || "/";
  if (current === "/" || current === "/dashboard") return "overview";
  for (const [route, id] of Object.entries(LEGACY_PARENT)) {
    if (current === route || current.startsWith(`${route}/`)) return id;
  }
  const match = NAV_ITEMS.find(
    (item) => current === item.href || current.startsWith(`${item.href}/`),
  );
  return match?.id ?? "overview";
}

export function isNavItemActive(item: NavItemConfig, pathname: string | null): boolean {
  return workspaceIdForPath(pathname) === item.id;
}

export function resolveActiveNavItem(pathname: string | null): NavItemConfig {
  const id = workspaceIdForPath(pathname);
  return NAV_ITEMS.find((item) => item.id === id) ?? NAV_ITEMS[0];
}
