import type { SVGProps } from "react";

export type PortalIconName =
  | "overview"
  | "corrections"
  | "ntrip"
  | "devices"
  | "usage"
  | "subscriptions"
  | "support"
  | "settings"
  | "bell"
  | "help"
  | "menu"
  | "close"
  | "chevron-down"
  | "copy"
  | "eye"
  | "eye-off"
  | "plus"
  | "search"
  | "arrow-right"
  | "check"
  | "alert"
  | "user"
  | "logout"
  | "edit"
  | "trash"
  | "external";

function IconPaths({ name }: { name: PortalIconName }) {
  switch (name) {
    case "overview":
      return (
        <>
          <rect x="3.5" y="3.5" width="7" height="7" rx="1" />
          <rect x="13.5" y="3.5" width="7" height="7" rx="1" />
          <rect x="3.5" y="13.5" width="7" height="7" rx="1" />
          <rect x="13.5" y="13.5" width="7" height="7" rx="1" />
        </>
      );
    case "corrections":
      return (
        <>
          <circle cx="12" cy="12" r="2" />
          <path d="M7.05 7.05a7 7 0 0 0 0 9.9M16.95 16.95a7 7 0 0 0 0-9.9" />
          <path d="M4.22 4.22a11 11 0 0 0 0 15.56M19.78 19.78a11 11 0 0 0 0-15.56" />
        </>
      );
    case "ntrip":
      return (
        <>
          <path d="M12 20v-7" />
          <path d="M8.5 20h7" />
          <path d="M6.5 5.5a8 8 0 0 1 11 0" />
          <path d="M4.2 2.8a11.5 11.5 0 0 1 15.6 0" />
          <circle cx="12" cy="10" r="3" />
        </>
      );
    case "devices":
      return (
        <>
          <rect x="7" y="3.5" width="10" height="17" rx="2" />
          <path d="M10.5 17.5h3" />
          <path d="M12 6.5v2" />
        </>
      );
    case "usage":
      return (
        <>
          <path d="M4 20V10M10 20V4M16 20v-7M22 20H2" />
        </>
      );
    case "subscriptions":
      return (
        <>
          <rect x="3" y="5" width="18" height="14" rx="2" />
          <path d="M3 9.5h18M6.5 15h4" />
        </>
      );
    case "support":
      return (
        <>
          <circle cx="12" cy="12" r="8.5" />
          <circle cx="12" cy="12" r="3.5" />
          <path d="m6 6 3.5 3.5M18 6l-3.5 3.5M6 18l3.5-3.5M18 18l-3.5-3.5" />
        </>
      );
    case "settings":
      return (
        <>
          <path d="M4 6h16M4 12h16M4 18h16" />
          <circle cx="8" cy="6" r="2" fill="currentColor" stroke="none" />
          <circle cx="16" cy="12" r="2" fill="currentColor" stroke="none" />
          <circle cx="10" cy="18" r="2" fill="currentColor" stroke="none" />
        </>
      );
    case "bell":
      return (
        <>
          <path d="M6 9a6 6 0 0 1 12 0c0 4 1.5 5.5 2 6H4c.5-.5 2-2 2-6Z" />
          <path d="M9.5 18a2.5 2.5 0 0 0 5 0" />
        </>
      );
    case "help":
      return (
        <>
          <circle cx="12" cy="12" r="9" />
          <path d="M9.5 9a2.5 2.5 0 1 1 3.7 2.2c-.8.5-1.2 1-1.2 2.3" />
          <path d="M12 17h.01" />
        </>
      );
    case "menu":
      return <path d="M4 7h16M4 12h16M4 17h16" />;
    case "close":
      return <path d="m6 6 12 12M18 6 6 18" />;
    case "chevron-down":
      return <path d="m6 9 6 6 6-6" />;
    case "copy":
      return (
        <>
          <rect x="8" y="8" width="11" height="11" rx="1.5" />
          <path d="M16 8V5.5A1.5 1.5 0 0 0 14.5 4h-9A1.5 1.5 0 0 0 4 5.5v9A1.5 1.5 0 0 0 5.5 16H8" />
        </>
      );
    case "eye":
      return (
        <>
          <path d="M2.5 12s3.5-6 9.5-6 9.5 6 9.5 6-3.5 6-9.5 6-9.5-6-9.5-6Z" />
          <circle cx="12" cy="12" r="2.8" />
        </>
      );
    case "eye-off":
      return (
        <>
          <path d="M3 3l18 18" />
          <path d="M10.6 6.2A10.6 10.6 0 0 1 12 6c6 0 9.5 6 9.5 6a17 17 0 0 1-3.2 3.7M6.2 6.8A16.7 16.7 0 0 0 2.5 12s3.5 6 9.5 6a10.4 10.4 0 0 0 4.2-.9" />
        </>
      );
    case "plus":
      return <path d="M12 5v14M5 12h14" />;
    case "search":
      return (
        <>
          <circle cx="11" cy="11" r="6.5" />
          <path d="m16 16 4.5 4.5" />
        </>
      );
    case "arrow-right":
      return <path d="M4 12h16M14 6l6 6-6 6" />;
    case "check":
      return <path d="m5 12 4.5 4.5L19 7" />;
    case "alert":
      return (
        <>
          <path d="M12 3.5 21 20H3L12 3.5Z" />
          <path d="M12 9v4.5M12 17h.01" />
        </>
      );
    case "user":
      return (
        <>
          <circle cx="12" cy="8" r="3.5" />
          <path d="M5 20a7 7 0 0 1 14 0" />
        </>
      );
    case "logout":
      return (
        <>
          <path d="M10 4H5.5A1.5 1.5 0 0 0 4 5.5v13A1.5 1.5 0 0 0 5.5 20H10" />
          <path d="M14 8l4 4-4 4M8 12h10" />
        </>
      );
    case "edit":
      return (
        <>
          <path d="M4 20h4l10.5-10.5a2.1 2.1 0 0 0-3-3L5 17v3Z" />
          <path d="m14 6 4 4" />
        </>
      );
    case "trash":
      return (
        <>
          <path d="M4 7h16M9 7V4.5h6V7M6.5 7l.8 13h9.4l.8-13" />
          <path d="M10 11v5M14 11v5" />
        </>
      );
    case "external":
      return (
        <>
          <path d="M14 4h6v6M20 4l-9 9" />
          <path d="M18 14v5H5V6h5" />
        </>
      );
    default:
      return null;
  }
}

export function PortalIcon({
  name,
  size = 18,
  ...props
}: SVGProps<SVGSVGElement> & { name: PortalIconName; size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.6"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
      {...props}
    >
      <IconPaths name={name} />
    </svg>
  );
}
