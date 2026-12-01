import { PortalDemoProvider } from "../../../components/portal/PortalDemoProvider";
import { PortalShell } from "../../../components/portal/PortalShell";

export default function PortalLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <PortalDemoProvider>
      <PortalShell>{children}</PortalShell>
    </PortalDemoProvider>
  );
}
