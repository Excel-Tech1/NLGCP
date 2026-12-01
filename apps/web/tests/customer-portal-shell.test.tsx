import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PortalDemoProvider } from "../components/portal/PortalDemoProvider";
import { PortalShell } from "../components/portal/PortalShell";
import { PORTAL_NAV_ITEMS } from "../components/portal/nav-config";
import { PortalCorrectionsPage } from "../components/portal/pages/CorrectionsPage";
import { PortalDevicesPage } from "../components/portal/pages/DevicesPage";
import { PortalNtripPage } from "../components/portal/pages/NtripPage";
import { PortalOverviewPage } from "../components/portal/pages/OverviewPage";
import { PortalSettingsPage } from "../components/portal/pages/SettingsPage";
import { PortalSubscriptionsPage } from "../components/portal/pages/SubscriptionsPage";
import { PortalSupportPage } from "../components/portal/pages/SupportPage";
import { PortalUsagePage } from "../components/portal/pages/UsagePage";

let mockedPathname = "/portal";

vi.mock("next/navigation", () => ({
  usePathname: () => mockedPathname,
}));

function renderPortal(ui: React.ReactNode) {
  return render(
    <PortalDemoProvider>
      <PortalShell>{ui}</PortalShell>
    </PortalDemoProvider>,
  );
}

const PAGE_CASES = [
  ["/portal", "Overview", PortalOverviewPage, "Good morning, Amara."],
  ["/portal/corrections", "Corrections", PortalCorrectionsPage, "Correction services"],
  ["/portal/ntrip", "NTRIP Connection", PortalNtripPage, "Connection configuration"],
  ["/portal/devices", "My Devices", PortalDevicesPage, "Registered GNSS equipment"],
  ["/portal/usage", "Usage & Activity", PortalUsagePage, "Session and usage history"],
  ["/portal/subscriptions", "Subscriptions", PortalSubscriptionsPage, "Plan and entitlement"],
  ["/portal/support", "Support Centre", PortalSupportPage, "Technical support"],
  ["/portal/settings", "Account Settings", PortalSettingsPage, "Account and security"],
] as const;

describe("Customer portal shell and navigation", () => {
  beforeEach(() => {
    mockedPathname = "/portal";
  });

  it("renders all eight portal sections with the correct route active", () => {
    renderPortal(<PortalOverviewPage />);

    const nav = screen.getByRole("navigation", { name: "Customer portal sections" });
    expect(within(nav).getAllByRole("link")).toHaveLength(8);

    for (const item of PORTAL_NAV_ITEMS) {
      const link = within(nav).getByRole("link", {
        name: new RegExp(`^${item.label}`),
      });
      expect(link).toHaveAttribute("href", item.href);
    }

    expect(
      within(nav).getByRole("link", { name: /^Overview/ }),
    ).toHaveAttribute("aria-current", "page");
    expect(
      within(nav).getByRole("link", { name: /^Corrections/ }),
    ).not.toHaveAttribute("aria-current");
  });

  it("renders every portal page with its own heading, active navigation item, and demo provenance", () => {
    for (const [pathname, navLabel, Page, heading] of PAGE_CASES) {
      mockedPathname = pathname;
      const { unmount } = renderPortal(<Page />);

      expect(
        screen.getByRole("heading", { level: 1, name: heading }),
      ).toBeInTheDocument();

      const nav = screen.getByRole("navigation", { name: "Customer portal sections" });
      expect(
        within(nav).getByRole("link", {
          name: new RegExp(`^${navLabel}`),
        }),
      ).toHaveAttribute("aria-current", "page");

      expect(
        screen.queryAllByText(/^DEMO( DATA)?$/).length,
      ).toBeGreaterThan(0);

      unmount();
    }
  });

  it("toggles mobile navigation and keeps an explicit prototype boundary", async () => {
    const user = userEvent.setup();
    renderPortal(<PortalOverviewPage />);

    const menuButton = screen.getByRole("button", { name: "Open navigation" });
    expect(menuButton).toHaveAttribute("aria-expanded", "false");

    await user.click(menuButton);
    expect(
      screen.getByRole("button", { name: "Close navigation" }),
    ).toHaveAttribute("aria-expanded", "true");

    await user.click(screen.getByRole("button", { name: "Close navigation" }));
    expect(
      screen.getByRole("button", { name: "Open navigation" }),
    ).toHaveAttribute("aria-expanded", "false");

    expect(screen.getByText("Prototype environment")).toBeInTheDocument();
    expect(
      screen.getByText(/No production authentication, billing, or NTRIP provisioning/i),
    ).toBeInTheDocument();
  });

  it("opens notifications, shows unread state, marks one read, and marks all read", async () => {
    const user = userEvent.setup();
    renderPortal(<PortalOverviewPage />);

    const bell = screen.getByRole("button", { name: "Notifications, 3 unread" });
    await user.click(bell);

    const dialog = screen.getByRole("dialog", { name: "Notifications" });
    expect(within(dialog).getByText("Demonstration notices only")).toBeInTheDocument();
    expect(within(dialog).getAllByRole("button", { name: "Mark read" })).toHaveLength(3);

    await user.click(within(dialog).getAllByRole("button", { name: "Mark read" })[0]);
    expect(
      screen.getByRole("button", { name: "Notifications, 2 unread" }),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: "Mark all read" }));
    expect(screen.getByRole("button", { name: "Notifications" })).toBeInTheDocument();
  });

  it("opens the profile menu and exposes prototype exit and account links", async () => {
    const user = userEvent.setup();
    renderPortal(<PortalOverviewPage />);

    await user.click(
      screen.getByRole("button", { name: /Amara Okafor.*Sahel Geomatics/i }),
    );

    const menu = screen.getByRole("menu");
    expect(
      within(menu).getByRole("menuitem", { name: /Account settings/ }),
    ).toHaveAttribute("href", "/portal/settings");
    expect(
      within(menu).getByRole("menuitem", { name: /Support centre/ }),
    ).toHaveAttribute("href", "/portal/support");
    expect(
      within(menu).getByRole("menuitem", { name: /Exit prototype/ }),
    ).toHaveAttribute("href", "/login");
  });
});
