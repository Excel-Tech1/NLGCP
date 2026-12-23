import type { Metadata } from "next";
import { PortalSupportPage } from "../../../../components/portal/pages/SupportPage";

export const metadata: Metadata = {
  title: "Support Centre",
};

export default function SupportPage() {
  return <PortalSupportPage />;
}
