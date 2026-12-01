import type { Metadata } from "next";
import { PortalCorrectionsPage } from "../../../../components/portal/pages/CorrectionsPage";

export const metadata: Metadata = {
  title: "Corrections",
};

export default function CorrectionsPage() {
  return <PortalCorrectionsPage />;
}
