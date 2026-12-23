"use client";

import {
  useEffect,
  useId,
  useRef,
  useState,
  type ReactNode,
} from "react";
import type {
  AvailabilityState,
  ConnectionState,
  DeviceStatus,
  ProvenanceLabel,
  SessionResult,
} from "../../lib/portal/types";
import { PortalIcon } from "./PortalIcon";

export type PortalTone = "success" | "warning" | "error" | "info" | "neutral";

export function toneForAvailability(state: AvailabilityState): PortalTone {
  switch (state) {
    case "AVAILABLE":
      return "success";
    case "EXPERIMENTAL":
      return "warning";
    case "UNAVAILABLE":
      return "error";
    case "RESEARCH_ONLY":
      return "info";
    default:
      return "neutral";
  }
}

export function toneForDeviceStatus(status: DeviceStatus): PortalTone {
  switch (status) {
    case "CONNECTED":
      return "success";
    case "DISABLED":
      return "error";
    default:
      return "neutral";
  }
}

export function toneForConnectionState(state: ConnectionState): PortalTone {
  switch (state) {
    case "CONNECTED":
      return "success";
    case "AWAITING_CONNECTION":
    case "DISCONNECTED":
      return "warning";
    case "AUTHENTICATION_FAILED":
    case "SERVICE_UNAVAILABLE":
      return "error";
    default:
      return "neutral";
  }
}

export function toneForSessionResult(result: SessionResult): PortalTone {
  switch (result) {
    case "COMPLETED":
      return "success";
    case "DISCONNECTED":
      return "warning";
    case "AUTHENTICATION_FAILED":
    case "SERVICE_UNAVAILABLE":
      return "error";
    default:
      return "neutral";
  }
}

export function StatusChip({
  tone = "neutral",
  children,
}: {
  tone?: PortalTone;
  children: ReactNode;
}) {
  return (
    <span className={`cp-status cp-status--${tone}`}>
      <span className="cp-status-dot" aria-hidden="true" />
      {children}
    </span>
  );
}

export function ProvenanceTag({
  label,
  verbose = false,
}: {
  label: ProvenanceLabel;
  verbose?: boolean;
}) {
  return (
    <span className="cp-provenance" data-provenance={label}>
      {verbose ? label : label.replace(" DATA", "")}
    </span>
  );
}

export function DemoBanner({
  title = "Demonstration environment",
  children = "Portal records and interactions are local demonstration data. No production customer, billing, authentication, or NTRIP service is connected.",
}: {
  title?: string;
  children?: ReactNode;
}) {
  return (
    <aside className="cp-demo-banner" aria-label={title}>
      <span className="cp-demo-mark" aria-hidden="true">
        CP-01
      </span>
      <div>
        <p className="cp-demo-title">{title}</p>
        <p className="cp-demo-copy">{children}</p>
      </div>
      <ProvenanceTag label="DEMO DATA" />
    </aside>
  );
}

export function PageHeader({
  eyebrow,
  title,
  description,
  actions,
  meta,
}: {
  eyebrow: string;
  title: string;
  description?: string;
  actions?: ReactNode;
  meta?: ReactNode;
}) {
  return (
    <header className="cp-page-header">
      <div className="cp-page-header-copy">
        <p className="cp-eyebrow">{eyebrow}</p>
        <h1 className="cp-page-title">{title}</h1>
        {description ? <p className="cp-page-description">{description}</p> : null}
        {meta ? <div className="cp-page-meta">{meta}</div> : null}
      </div>
      {actions ? <div className="cp-page-actions">{actions}</div> : null}
    </header>
  );
}

export function Panel({
  title,
  description,
  action,
  children,
  className = "",
  id,
}: {
  title?: string;
  description?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
  id?: string;
}) {
  return (
    <section className={`cp-panel ${className}`.trim()} id={id}>
      {title || action ? (
        <div className="cp-panel-header">
          <div>
            {title ? <h2 className="cp-panel-title">{title}</h2> : null}
            {description ? (
              <p className="cp-panel-description">{description}</p>
            ) : null}
          </div>
          {action ? <div className="cp-panel-action">{action}</div> : null}
        </div>
      ) : null}
      <div className="cp-panel-body">{children}</div>
    </section>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: ReactNode;
}) {
  return (
    <div className="cp-empty">
      <div className="cp-empty-mark" aria-hidden="true">
        <PortalIcon name="search" size={20} />
      </div>
      <p className="cp-empty-title">{title}</p>
      <p className="cp-empty-description">{description}</p>
      {action ? <div className="cp-empty-action">{action}</div> : null}
    </div>
  );
}

export function Notice({
  tone = "neutral",
  title,
  children,
}: {
  tone?: PortalTone;
  title?: string;
  children: ReactNode;
}) {
  return (
    <div className={`cp-notice cp-notice--${tone}`} role="status">
      <span className="cp-notice-icon" aria-hidden="true">
        <PortalIcon name={tone === "success" ? "check" : "alert"} size={16} />
      </span>
      <div>
        {title ? <p className="cp-notice-title">{title}</p> : null}
        <div className="cp-notice-copy">{children}</div>
      </div>
    </div>
  );
}

export interface DefinitionItem {
  term: string;
  value: ReactNode;
  mono?: boolean;
}

export function DefinitionList({
  items,
  className = "",
}: {
  items: readonly DefinitionItem[];
  className?: string;
}) {
  return (
    <dl className={`cp-definition-list ${className}`.trim()}>
      {items.map((item) => (
        <div className="cp-definition-row" key={item.term}>
          <dt>{item.term}</dt>
          <dd className={item.mono ? "cp-mono" : undefined}>{item.value}</dd>
        </div>
      ))}
    </dl>
  );
}

async function writeToClipboard(value: string): Promise<boolean> {
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(value);
      return true;
    } catch {
      return false;
    }
  }

  if (typeof document === "undefined") {
    return false;
  }

  const textarea = document.createElement("textarea");
  textarea.value = value;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  let copied = false;
  try {
    copied = typeof document.execCommand === "function" && document.execCommand("copy");
  } catch {
    copied = false;
  }
  document.body.removeChild(textarea);
  return copied;
}

export function CopyButton({
  value,
  label,
}: {
  value: string;
  label: string;
}) {
  const [state, setState] = useState<"idle" | "copied" | "failed">("idle");

  useEffect(() => {
    if (state === "idle") {
      return;
    }
    const timer = window.setTimeout(() => setState("idle"), 1800);
    return () => window.clearTimeout(timer);
  }, [state]);

  return (
    <button
      type="button"
      className="cp-copy-button"
      onClick={async () => {
        const copied = await writeToClipboard(value);
        setState(copied ? "copied" : "failed");
      }}
      aria-label={`Copy ${label}`}
      title={`Copy ${label}`}
      data-copy-state={state}
    >
      <PortalIcon name={state === "copied" ? "check" : "copy"} size={14} />
      <span>{state === "copied" ? "Copied" : state === "failed" ? "Failed" : "Copy"}</span>
    </button>
  );
}

export function Modal({
  title,
  description,
  onClose,
  children,
  footer,
  wide = false,
}: {
  title: string;
  description?: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
  wide?: boolean;
}) {
  const titleId = useId();
  const descriptionId = useId();
  const dialogRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const previousOverflow = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    dialogRef.current?.focus();
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => {
      document.body.style.overflow = previousOverflow;
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [onClose]);

  return (
    <div
      className="cp-modal-backdrop"
      onMouseDown={(event) => {
        if (event.target === event.currentTarget) {
          onClose();
        }
      }}
    >
      <div
        className={`cp-modal${wide ? " cp-modal--wide" : ""}`}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        aria-describedby={description ? descriptionId : undefined}
        tabIndex={-1}
        ref={dialogRef}
      >
        <div className="cp-modal-header">
          <div>
            <h2 className="cp-modal-title" id={titleId}>
              {title}
            </h2>
            {description ? (
              <p className="cp-modal-description" id={descriptionId}>
                {description}
              </p>
            ) : null}
          </div>
          <button
            type="button"
            className="cp-icon-button"
            onClick={onClose}
            aria-label="Close dialog"
          >
            <PortalIcon name="close" size={18} />
          </button>
        </div>
        <div className="cp-modal-body">{children}</div>
        {footer ? <div className="cp-modal-footer">{footer}</div> : null}
      </div>
    </div>
  );
}

export function FieldError({ children }: { children?: ReactNode }) {
  if (!children) {
    return null;
  }
  return (
    <p className="cp-field-error" role="alert">
      {children}
    </p>
  );
}
