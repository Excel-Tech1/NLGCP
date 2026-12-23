import Link from "next/link";
import type { ReactNode } from "react";
import { PortalIcon } from "../PortalIcon";
import { ProvenanceTag } from "../PortalPrimitives";

export function AuthShell({
  eyebrow,
  title,
  description,
  children,
  footer,
}: {
  eyebrow: string;
  title: string;
  description: string;
  children: ReactNode;
  footer?: ReactNode;
}) {
  return (
    <div className="cp-root cp-auth-root">
      <div className="cp-auth-shell">
        <aside className="cp-auth-brand" aria-label="NLGCP customer portal">
          <Link className="cp-auth-brand-link" href="/login">
            <span className="cp-auth-brand-mark" aria-hidden="true">
              <svg viewBox="0 0 32 32" width="34" height="34">
                <rect x="1" y="1" width="30" height="30" rx="3" fill="none" stroke="currentColor" />
                <path d="M8 22 16 8l8 14M11 18h10" fill="none" stroke="currentColor" strokeWidth="1.3" />
                <circle cx="16" cy="8" r="1.6" fill="currentColor" />
              </svg>
            </span>
            <span>
              <span className="cp-auth-brand-name">NLGCP</span>
              <span className="cp-auth-brand-subtitle">Customer Portal</span>
            </span>
          </Link>
          <div className="cp-auth-brand-copy">
            <p className="cp-auth-brand-eyebrow">Nigeria GNSS Correction Platform</p>
            <h1>Precision correction services, clearly presented.</h1>
            <p>
              A customer workspace for reviewing correction access, NTRIP
              configuration, devices, and service activity.
            </p>
          </div>
          <div className="cp-auth-brand-meta">
            <div>
              <span>Environment</span>
              <strong>CP-01 frontend prototype</strong>
            </div>
            <div>
              <span>Service state</span>
              <strong>No production provisioning</strong>
            </div>
            <ProvenanceTag label="DEMO DATA" />
          </div>
        </aside>

        <main className="cp-auth-panel">
          <div className="cp-auth-panel-inner">
            <div className="cp-auth-heading">
              <p className="cp-eyebrow">{eyebrow}</p>
              <h2>{title}</h2>
              <p>{description}</p>
            </div>
            <div className="cp-auth-notice">
              <PortalIcon name="alert" size={16} />
              <p>
                Frontend prototype only. Authentication, account creation, password
                reset, and session management are not implemented.
              </p>
            </div>
            {children}
            {footer ? <div className="cp-auth-footer">{footer}</div> : null}
            <p className="cp-auth-legal">
              Do not enter real credentials or personal data. This prototype is not a
              public production customer service.
            </p>
          </div>
        </main>
      </div>
    </div>
  );
}
