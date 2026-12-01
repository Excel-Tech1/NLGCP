"use client";

import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { MissionControlShell } from "./MissionControlShell";
import { TelemetryProvider } from "./TelemetryProvider";

const CUSTOMER_STANDALONE_PATHS = new Set([
  "/login",
  "/register",
  "/forgot-password",
]);

export function AppChrome({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const isCustomerRoute =
    pathname === "/portal" ||
    pathname.startsWith("/portal/") ||
    CUSTOMER_STANDALONE_PATHS.has(pathname);

  if (isCustomerRoute) {
    return <>{children}</>;
  }

  return (
    <TelemetryProvider>
      <MissionControlShell>{children}</MissionControlShell>
    </TelemetryProvider>
  );
}
