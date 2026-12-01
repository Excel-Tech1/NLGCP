import type { Metadata } from "next";
import { PortalOverviewPage } from "../../../components/portal/pages/OverviewPage";

export const metadata: Metadata = {
  title: "Overview",
};

export default function PortalPage() {
  return <PortalOverviewPage />;
}
