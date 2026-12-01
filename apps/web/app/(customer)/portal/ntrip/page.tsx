import type { Metadata } from "next";
import { PortalNtripPage } from "../../../../components/portal/pages/NtripPage";

export const metadata: Metadata = {
  title: "NTRIP Connection",
};

export default function NtripPage() {
  return <PortalNtripPage />;
}
