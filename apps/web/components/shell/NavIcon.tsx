import type { NavIconId } from "./nav-config";

const PATHS: Record<NavIconId, React.ReactNode> = {
  overview: (
    <>
      <rect x="2" y="2" width="5" height="5" />
      <rect x="9" y="2" width="5" height="5" />
      <rect x="2" y="9" width="5" height="5" />
      <rect x="9" y="9" width="5" height="5" />
    </>
  ),
  infrastructure: (
    <>
      <circle cx="8" cy="5.5" r="1.5" />
      <path d="M5 13.5 8 7l3 6.5" />
      <path d="M4.2 3.2a5.2 5.2 0 0 0 0 4.6" />
      <path d="M11.8 3.2a5.2 5.2 0 0 1 0 4.6" />
    </>
  ),
  corrections: (
    <>
      <circle cx="8" cy="8" r="5.5" />
      <circle cx="8" cy="8" r="2" />
      <path d="M8 1.5v2M8 12.5v2M1.5 8h2M12.5 8h2" />
    </>
  ),
  replay: (
    <path d="M3 8a5 5 0 1 1 1.5 3.6M3 12V8.5M3 8h3.5M8 6v2.5l2 1.5" />
  ),
  research: (
    <path d="M6 2.5h4M7 2.5v4L3.8 12a1.5 1.5 0 0 0 1.3 2.2h5.8a1.5 1.5 0 0 0 1.3-2.2L9 6.5v-4" />
  ),
  architecture: (
    <>
      <rect x="2" y="6" width="4" height="4" />
      <rect x="10" y="2.5" width="4" height="4" />
      <rect x="10" y="9.5" width="4" height="4" />
      <path d="M6 8h2.5M8 4.5V8M8 11.5V8" />
    </>
  ),
  security: (
    <path d="M8 2 13 4v4c0 3-2.1 5-5 6-2.9-1-5-3-5-6V4l5-2z" />
  ),
};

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
  return <svg {...shared}>{PATHS[id]}</svg>;
}
