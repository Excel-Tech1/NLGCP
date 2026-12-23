/**
 * Deterministic technical formatters for Mission Control numeric, timestamp,
 * and byte displays. Always surface explicit unavailable labels when values
 * are missing rather than fabricating zeros.
 */

export function formatUtcClock(ms: number): string {
  const d = new Date(ms);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getUTCFullYear()}-${pad(d.getUTCMonth() + 1)}-${pad(d.getUTCDate())} ${pad(
    d.getUTCHours(),
  )}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())} UTC`;
}

export function formatUtcTimeShort(iso: string | null | undefined): string {
  if (!iso) {
    return "UNAVAILABLE";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return iso;
  }
  const d = new Date(parsed);
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${pad(d.getUTCHours())}:${pad(d.getUTCMinutes())}:${pad(d.getUTCSeconds())} UTC`;
}

export function formatUtcTimestamp(iso: string | null | undefined): string {
  if (!iso) {
    return "UNAVAILABLE";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return iso;
  }
  return formatUtcClock(parsed);
}

export function formatRelativeAge(
  iso: string | null | undefined,
  nowMs: number,
): string {
  if (!iso) {
    return "UNAVAILABLE";
  }
  const parsed = Date.parse(iso);
  if (Number.isNaN(parsed)) {
    return "UNKNOWN";
  }
  const diffSec = Math.max(0, Math.floor((nowMs - parsed) / 1000));
  if (diffSec < 60) {
    return `${diffSec}s ago`;
  }
  const mins = Math.floor(diffSec / 60);
  const secs = diffSec % 60;
  if (mins < 60) {
    return `${mins}m ${String(secs).padStart(2, "0")}s ago`;
  }
  const hrs = Math.floor(mins / 60);
  const remMins = mins % 60;
  if (hrs < 24) {
    return `${hrs}h ${String(remMins).padStart(2, "0")}m ago`;
  }
  const days = Math.floor(hrs / 24);
  return `${days}d ${hrs % 24}h ago`;
}

export function formatCount(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(value)) {
    return "NOT AVAILABLE";
  }
  return new Intl.NumberFormat("en-US").format(value);
}

export function formatBytes(bytes: number | null | undefined): string {
  if (bytes === null || bytes === undefined || Number.isNaN(bytes) || bytes < 0) {
    return "NOT AVAILABLE";
  }
  if (bytes < 1024) {
    return `${bytes} B`;
  }
  if (bytes < 1024 * 1024) {
    return `${(bytes / 1024).toFixed(1)} KB`;
  }
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export function formatLatencyMs(ms: number | null | undefined): string {
  if (ms === null || ms === undefined || Number.isNaN(ms)) {
    return "—";
  }
  return `${ms.toFixed(1)} ms`;
}

export function formatValue(
  value: string | number | boolean | null | undefined,
  fallback = "NOT AVAILABLE",
): string {
  if (value === null || value === undefined || value === "") {
    return fallback;
  }
  return String(value);
}
