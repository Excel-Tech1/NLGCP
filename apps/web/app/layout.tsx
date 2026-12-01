import type { Metadata } from "next";
import { AppChrome } from "../components/shell/AppChrome";
import "./style.css";

export const metadata: Metadata = {
  title: "NLGCP Operations Centre — Mission Control Interface",
  description:
    "Read-only GNSS control-plane telemetry and Mission Control interface for NLGCP loopback validation",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>
        <AppChrome>{children}</AppChrome>
      </body>
    </html>
  );
}
