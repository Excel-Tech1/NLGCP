import type { ReactNode } from "react";

export interface AlertNoticeProps {
  tone: "critical" | "warning" | "blocked" | "info";
  title: string;
  message: ReactNode;
  action?: ReactNode;
}

export function AlertNotice({ tone, title, message, action }: AlertNoticeProps) {
  const role = tone === "critical" ? "alert" : "status";
  return (
    <div className={`mc-alert mc-alert--${tone}`} role={role}>
      <div className="mc-alert-content">
        <p className="mc-alert-title">{title}</p>
        <p className="mc-alert-message">{message}</p>
      </div>
      {action ? <div>{action}</div> : null}
    </div>
  );
}
