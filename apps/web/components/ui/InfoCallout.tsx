import type { ReactNode } from "react";

export interface InfoCalloutProps {
  title: string;
  message: ReactNode;
  action?: ReactNode;
}

export function InfoCallout({ title, message, action }: InfoCalloutProps) {
  return (
    <div className="mc-info-callout" role="note">
      <div className="mc-info-callout-body">
        <p className="mc-info-callout-title">{title}</p>
        <p className="mc-info-callout-message">{message}</p>
      </div>
      {action ? <div className="mc-info-callout-action">{action}</div> : null}
    </div>
  );
}
