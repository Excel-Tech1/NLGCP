const MONTHS = [
  "Jan",
  "Feb",
  "Mar",
  "Apr",
  "May",
  "Jun",
  "Jul",
  "Aug",
  "Sep",
  "Oct",
  "Nov",
  "Dec",
] as const;

function parseDate(value: string | null | undefined): Date | null {
  if (!value) {
    return null;
  }
  const parsed = Date.parse(value);
  return Number.isNaN(parsed) ? null : new Date(parsed);
}

export function formatPortalDate(value: string | null | undefined): string {
  const date = parseDate(value);
  if (!date) {
    return "NOT AVAILABLE";
  }
  return `${String(date.getUTCDate()).padStart(2, "0")} ${
    MONTHS[date.getUTCMonth()]
  } ${date.getUTCFullYear()}`;
}

export function formatPortalDateTime(value: string | null | undefined): string {
  const date = parseDate(value);
  if (!date) {
    return "NOT AVAILABLE";
  }
  return `${formatPortalDate(value)} · ${String(date.getUTCHours()).padStart(
    2,
    "0",
  )}:${String(date.getUTCMinutes()).padStart(2, "0")} UTC`;
}

export function formatDuration(seconds: number | null | undefined): string {
  if (seconds === null || seconds === undefined || Number.isNaN(seconds)) {
    return "NOT AVAILABLE";
  }
  const safe = Math.max(0, Math.round(seconds));
  const hours = Math.floor(safe / 3600);
  const minutes = Math.floor((safe % 3600) / 60);
  const remainder = safe % 60;
  if (hours > 0) {
    return `${hours}h ${String(minutes).padStart(2, "0")}m`;
  }
  return `${minutes}m ${String(remainder).padStart(2, "0")}s`;
}

export function formatInitials(fullName: string): string {
  return fullName
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0]?.toUpperCase() ?? "")
    .join("");
}

export function formatSessionResult(result: string): string {
  switch (result) {
    case "COMPLETED":
      return "Completed";
    case "DISCONNECTED":
      return "Disconnected";
    case "AUTHENTICATION_FAILED":
      return "Authentication failed";
    case "SERVICE_UNAVAILABLE":
      return "Service unavailable";
    default:
      return result.replaceAll("_", " ").toLowerCase();
  }
}

export function formatIssueCategory(category: string): string {
  switch (category) {
    case "NTRIP_CONNECTION":
      return "NTRIP connection";
    case "RTK_POSITIONING":
      return "RTK positioning";
    case "RECEIVER_COMPATIBILITY":
      return "Receiver compatibility";
    case "ACCOUNT_BILLING":
      return "Account and billing";
    default:
      return "Other";
  }
}

export function formatPriority(priority: string): string {
  return priority.charAt(0) + priority.slice(1).toLowerCase();
}

export function formatAccountType(accountType: string): string {
  return accountType === "ORGANISATION" ? "Organisation" : "Individual surveyor";
}
