import type { Metadata } from "next";
import { PortalDevicesPage } from "../../../../components/portal/pages/DevicesPage";

export const metadata: Metadata = {
  title: "My Devices",
};

export default function DevicesPage() {
  return <PortalDevicesPage />;
}
