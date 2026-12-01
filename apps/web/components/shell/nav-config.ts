export type NavIconId =
  | "overview"
  | "stations"
  | "network"
  | "corrections"
  | "rtcm"
  | "ntrip"
  | "diagnostics"
  | "administration";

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
    breadcrumb: "OPS / OVERVIEW",
    pageTitle: "Mission Control Overview",
  },
  {
    id: "stations",
    label: "Reference Stations",
    href: "/dashboard/stations",
    breadcrumb: "OPS / STATIONS",
    pageTitle: "Reference Stations",
  },
  {
    id: "network",
    label: "GNSS Network",
    href: "/dashboard/network",
    breadcrumb: "OPS / NETWORK",
    pageTitle: "GNSS Network Map",
  },
  {
    id: "corrections",
    label: "Correction Engine",
    href: "/dashboard/corrections",
    breadcrumb: "OPS / CORRECTIONS",
    pageTitle: "Correction Engine",
  },
  {
    id: "rtcm",
    label: "RTCM Monitor",
    href: "/dashboard/rtcm",
    breadcrumb: "OPS / RTCM",
    pageTitle: "RTCM Monitor",
  },
  {
    id: "ntrip",
    label: "NTRIP Management",
    href: "/dashboard/ntrip",
    breadcrumb: "OPS / NTRIP",
    pageTitle: "NTRIP Management",
  },
  {
    id: "diagnostics",
    label: "Diagnostics",
    href: "/dashboard/diagnostics",
    breadcrumb: "OPS / DIAGNOSTICS",
    pageTitle: "Engineering Diagnostics",
  },
  {
    id: "administration",
    label: "Administration",
    href: "/dashboard/administration",
    breadcrumb: "OPS / ADMIN",
    pageTitle: "Administration (Read-Only)",
  },
];

export function isNavItemActive(item: NavItemConfig, pathname: string | null): boolean {
  const current = pathname || "/";
  if (item.id === "overview") {
    return current === "/" || current === "/dashboard";
  }
  return current === item.href || current.startsWith(`${item.href}/`);
}

export function resolveActiveNavItem(pathname: string | null): NavItemConfig {
  return NAV_ITEMS.find((item) => isNavItemActive(item, pathname)) ?? NAV_ITEMS[0];
}
