import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Loading portal",
};

export default function PortalLoading() {
  return (
    <div className="cp-root cp-loading-root" aria-busy="true" aria-label="Loading customer portal">
      <div className="cp-loading-shell">
        <div className="cp-skeleton cp-skeleton--sidebar" />
        <div className="cp-loading-main">
          <div className="cp-skeleton cp-skeleton--topbar" />
          <div className="cp-loading-content">
            <div className="cp-skeleton cp-skeleton--eyebrow" />
            <div className="cp-skeleton cp-skeleton--title" />
            <div className="cp-skeleton cp-skeleton--copy" />
            <div className="cp-skeleton cp-skeleton--banner" />
            <div className="cp-loading-grid">
              <div className="cp-skeleton cp-skeleton--panel" />
              <div className="cp-skeleton cp-skeleton--panel" />
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
