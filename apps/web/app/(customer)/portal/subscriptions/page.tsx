import type { Metadata } from "next";
import { PortalSubscriptionsPage } from "../../../../components/portal/pages/SubscriptionsPage";

export const metadata: Metadata = {
  title: "Subscriptions",
};

export default function SubscriptionsPage() {
  return <PortalSubscriptionsPage />;
}
