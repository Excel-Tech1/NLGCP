import type { Metadata } from "next";
import { PortalUsagePage } from "../../../../components/portal/pages/UsagePage";

export const metadata: Metadata = {
  title: "Usage & Activity",
};

export default function UsagePage() {
  return <PortalUsagePage />;
}
