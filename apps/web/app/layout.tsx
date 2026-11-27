import type { Metadata } from "next";
import "./style.css";

export const metadata: Metadata = {
  title: "NLGCP Operations Centre (Research Lab)",
  description: "Read-only control-plane telemetry for NLGCP loopback validation",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
