import type { NavIconId } from "./nav-config";

export function NavIcon({ id }: { id: NavIconId }) {
  const shared = {
    width: 16,
    height: 16,
    viewBox: "0 0 16 16",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.4,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };

  switch (id) {
    case "overview":
      return (
        <svg {...shared}>
          <rect x="2" y="2" width="5" height="5" />
          <rect x="9" y="2" width="5" height="5" />
          <rect x="2" y="9" width="5" height="5" />
          <rect x="9" y="9" width="5" height="5" />
        </svg>
      );
    case "stations":
      return (
        <svg {...shared}>
          <circle cx="8" cy="5.5" r="1.5" />
          <path d="M5 13.5 8 7l3 6.5" />
          <path d="M4.2 3.2a5.2 5.2 0 0 0 0 4.6" />
          <path d="M11.8 3.2a5.2 5.2 0 0 1 0 4.6" />
        </svg>
      );
    case "network":
      return (
        <svg {...shared}>
          <circle cx="3.5" cy="4" r="1.5" />
          <circle cx="12.5" cy="4.5" r="1.5" />
          <circle cx="8" cy="12" r="1.5" />
          <path d="M4.9 4.1 11 4.4M4.3 5.3 7.2 10.7M11.7 5.8 8.8 10.7" />
        </svg>
      );
    case "corrections":
      return (
        <svg {...shared}>
          <circle cx="8" cy="8" r="5.5" />
          <circle cx="8" cy="8" r="2" />
          <path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2" />
        </svg>
      );
    case "rtcm":
      return (
        <svg {...shared}>
          <path d="M1.5 8h2.5l1.6-4.2 2.4 8.4 2-5.4 1.4 1.2H14.5" />
        </svg>
      );
    case "ntrip":
      return (
        <svg {...shared}>
          <rect x="2" y="2.5" width="12" height="3.5" />
          <rect x="2" y="10" width="12" height="3.5" />
          <path d="M8 6v4M5 11.75h.01M5 4.25h.01" />
        </svg>
      );
    case "diagnostics":
      return (
        <svg {...shared}>
          <path d="M2.5 3h11v10h-11z" />
          <path d="M5 6.5h6M5 9.5h4" />
        </svg>
      );
    case "administration":
      return (
        <svg {...shared}>
          <path d="M8 2 13 4v4c0 3-2.1 5-5 6-2.9-1-5-3-5-6V4l5-2z" />
          <path d="M8 6v3M8 11h.01" />
        </svg>
      );
  }
}
