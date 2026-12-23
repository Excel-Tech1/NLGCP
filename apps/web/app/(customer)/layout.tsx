import type { Metadata } from "next";
import "./customer-portal.css";

export const metadata: Metadata = {
  title: {
    default: "NLGCP Customer Portal",
    template: "%s — NLGCP Customer Portal",
  },
  description:
    "Monochrome CP-01 frontend prototype for the NLGCP customer correction portal.",
  robots: {
    index: false,
    follow: false,
  },
};

export default function CustomerLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return <>{children}</>;
}
