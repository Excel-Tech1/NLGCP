import { Fragment, type ReactNode } from "react";

export interface KeyValueItem {
  key: string;
  label: string;
  value: ReactNode;
  mono?: boolean;
}

export interface KeyValueGridProps {
  items: ReadonlyArray<KeyValueItem>;
}

export function KeyValueGrid({ items }: KeyValueGridProps) {
  return (
    <dl className="mc-kv-grid">
      {items.map((item) => (
        <Fragment key={item.key}>
          <dt className="mc-kv-term">{item.label}</dt>
          <dd className={`mc-kv-value${item.mono ? " mc-mono" : ""}`}>{item.value}</dd>
        </Fragment>
      ))}
    </dl>
  );
}
