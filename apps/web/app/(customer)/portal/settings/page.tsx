import type { Metadata } from "next";
import { PortalSettingsPage } from "../../../../components/portal/pages/SettingsPage";

export const metadata: Metadata = {
  title: "Account Settings",
};

export default function SettingsPage() {
  return <PortalSettingsPage />;
}
