import type { PortalIconName } from "./PortalIcon";

export interface PortalNavItem {
  id: string;
  label: string;
  href: string;
  description: string;
  icon: PortalIconName;
}

export const PORTAL_NAV_ITEMS: readonly PortalNavItem[] = [
  {
    id: "overview",
    label: "Overview",
    href: "/portal",
    description: "Account and service summary",
    icon: "overview",
  },
  {
    id: "corrections",
    label: "Corrections",
    href: "/portal/corrections",
    description: "Correction services and availability",
    icon: "corrections",
  },
  {
    id: "ntrip",
    label: "NTRIP Connection",
    href: "/portal/ntrip",
    description: "Connection settings and receiver setup",
    icon: "ntrip",
  },
  {
    id: "devices",
    label: "My Devices",
    href: "/portal/devices",
    description: "Registered GNSS receivers",
    icon: "devices",
  },
  {
    id: "usage",
    label: "Usage & Activity",
    href: "/portal/usage",
    description: "Sessions, errors, and usage",
    icon: "usage",
  },
  {
    id: "subscriptions",
    label: "Subscriptions",
    href: "/portal/subscriptions",
    description: "Plan, validity, and payment records",
    icon: "subscriptions",
  },
  {
    id: "support",
    label: "Support Centre",
    href: "/portal/support",
    description: "Requests and knowledge base",
    icon: "support",
  },
  {
    id: "settings",
    label: "Account Settings",
    href: "/portal/settings",
    description: "Profile, security, and notifications",
    icon: "settings",
  },
] as const;

export function getPortalNavItem(pathname: string): PortalNavItem {
  const match = [...PORTAL_NAV_ITEMS]
    .sort((a, b) => b.href.length - a.href.length)
    .find(
      (item) =>
        pathname === item.href ||
        (item.href !== "/portal" && pathname.startsWith(`${item.href}/`)),
    );
  return match ?? PORTAL_NAV_ITEMS[0];
}

export function isPortalNavItemActive(
  item: PortalNavItem,
  pathname: string,
): boolean {
  if (item.href === "/portal") {
    return pathname === "/portal" || pathname === "/portal/";
  }
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}
