"use client";

import { useMemo, useState, type ReactNode } from "react";
import type { SystemState } from "../../lib/api/types";

export interface DataTableColumn<T> {
  key: string;
  header: string;
  align?: "left" | "right";
  mono?: boolean;
  status?: (row: T) => SystemState | null | undefined;
  sortValue?: (row: T) => string | number;
  render: (row: T) => ReactNode;
}

function statusVariant(state: SystemState): "ok" | "warn" | "err" | "info" | "neutral" {
  switch (state) {
    case "HEALTHY":
      return "ok";
    case "DEGRADED":
      return "warn";
    case "BLOCKED":
      return "err";
    case "UNAVAILABLE":
    case "UNKNOWN":
      return "neutral";
  }
}

export interface DataTableProps<T> {
  caption: string;
  columns: ReadonlyArray<DataTableColumn<T>>;
  rows: ReadonlyArray<T>;
  rowKey: (row: T, index: number) => string;
  loading?: boolean;
  errorMessage?: string | null;
  emptyMessage?: string;
  defaultSortKey?: string;
  defaultSortDir?: "asc" | "desc";
}

export function DataTable<T>({
  caption,
  columns,
  rows,
  rowKey,
  loading = false,
  errorMessage = null,
  emptyMessage = "NOT AVAILABLE",
  defaultSortKey,
  defaultSortDir = "asc",
}: DataTableProps<T>) {
  const [sortKey, setSortKey] = useState<string | null>(defaultSortKey ?? null);
  const [sortDir, setSortDir] = useState<"asc" | "desc">(defaultSortDir);

  const sortedRows = useMemo(() => {
    if (!sortKey) {
      return rows;
    }
    const column = columns.find((c) => c.key === sortKey);
    if (!column?.sortValue) {
      return rows;
    }
    const extractor = column.sortValue;
    return [...rows].sort((a, b) => {
      const va = extractor(a);
      const vb = extractor(b);
      const cmp =
        typeof va === "number" && typeof vb === "number"
          ? va - vb
          : String(va).localeCompare(String(vb), "en", { numeric: true });
      return sortDir === "asc" ? cmp : -cmp;
    });
  }, [columns, rows, sortDir, sortKey]);

  const handleSort = (key: string) => {
    if (sortKey === key) {
      setSortDir((prev) => (prev === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
  };

  return (
    <div className="mc-table-wrap">
      <table className="mc-table">
        <caption className="mc-sr-only">{caption}</caption>
        <thead>
          <tr>
            {columns.map((col) => {
              const isSorted = sortKey === col.key;
              const ariaSort = col.sortValue
                ? isSorted
                  ? sortDir === "asc"
                    ? "ascending"
                    : "descending"
                  : "none"
                : undefined;

              return (
                <th
                  key={col.key}
                  scope="col"
                  aria-sort={ariaSort}
                  className={col.align === "right" ? "mc-cell-right" : undefined}
                >
                  {col.sortValue ? (
                    <button
                      type="button"
                      className="mc-table-sort-btn"
                      onClick={() => handleSort(col.key)}
                    >
                      <span>{col.header}</span>
                      <span aria-hidden="true">
                        {isSorted ? (sortDir === "asc" ? "▲" : "▼") : "⇅"}
                      </span>
                    </button>
                  ) : (
                    col.header
                  )}
                </th>
              );
            })}
          </tr>
        </thead>
        <tbody>
          {loading && rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="mc-table-empty">
                Loading telemetry...
              </td>
            </tr>
          ) : errorMessage && rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="mc-table-empty">
                {errorMessage}
              </td>
            </tr>
          ) : sortedRows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="mc-table-empty">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            sortedRows.map((row, idx) => (
              <tr key={rowKey(row, idx)}>
                {columns.map((col) => {
                  const statusState = col.status?.(row);
                  const cls = [
                    col.mono ? "mc-mono" : "",
                    col.align === "right" ? "mc-cell-right" : "",
                    statusState ? "mc-table-status-cell" : "",
                    statusState ? `mc-table-status-cell--${statusVariant(statusState)}` : "",
                  ]
                    .filter(Boolean)
                    .join(" ");
                  return (
                    <td
                      key={col.key}
                      className={cls || undefined}
                      data-status-state={statusState ?? undefined}
                    >
                      {col.render(row)}
                    </td>
                  );
                })}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  );
}
