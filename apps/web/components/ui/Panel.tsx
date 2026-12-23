import type { ReactNode } from "react";

export interface PanelProps {
  title: string;
  subtitle?: string;
  indexTag?: string;
  headingId?: string;
  actions?: ReactNode;
  footer?: ReactNode;
  tone?: "default" | "elevated" | "warning" | "critical";
  flush?: boolean;
  className?: string;
  children: ReactNode;
}

export function Panel({
  title,
  subtitle,
  indexTag,
  headingId,
  actions,
  footer,
  tone = "default",
  flush = false,
  className,
  children,
}: PanelProps) {
  const classes = [
    "mc-panel",
    tone !== "default" ? `mc-panel--${tone}` : "",
    className ?? "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <section className={classes} aria-labelledby={headingId}>
      <header className="mc-panel-header">
        <div className="mc-panel-title-wrap">
          <div className="mc-panel-title-line">
            {indexTag ? (
              <span className="mc-panel-index mc-mono" aria-hidden="true">
                {indexTag}
              </span>
            ) : null}
            <h2 id={headingId} className="mc-panel-title">
              {title}
            </h2>
          </div>
          {subtitle ? <p className="mc-panel-subtitle">{subtitle}</p> : null}
        </div>
        {actions ? <div className="mc-panel-actions">{actions}</div> : null}
      </header>
      <div className={flush ? "mc-panel-body mc-panel-body--flush" : "mc-panel-body"}>
        {children}
      </div>
      {footer ? <footer className="mc-panel-footer">{footer}</footer> : null}
    </section>
  );
}
