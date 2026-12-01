import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { PortalDemoProvider } from "../components/portal/PortalDemoProvider";
import { PortalCorrectionsPage } from "../components/portal/pages/CorrectionsPage";
import { PortalDevicesPage } from "../components/portal/pages/DevicesPage";
import { PortalNtripPage } from "../components/portal/pages/NtripPage";
import { PortalSettingsPage } from "../components/portal/pages/SettingsPage";
import { PortalSubscriptionsPage } from "../components/portal/pages/SubscriptionsPage";
import { PortalSupportPage } from "../components/portal/pages/SupportPage";
import { PortalUsagePage } from "../components/portal/pages/UsagePage";

function renderPage(ui: React.ReactNode) {
  return render(<PortalDemoProvider>{ui}</PortalDemoProvider>);
}

describe("Customer portal page interactions", () => {
  it("selects a correction service for local evaluation without implying entitlement", async () => {
    const user = userEvent.setup();
    renderPage(<PortalCorrectionsPage />);

    await user.click(
      screen.getByRole("radio", { name: /Virtual Reference Station/ }),
    );

    expect(screen.getByText("Service selected for evaluation")).toBeInTheDocument();
    expect(
      screen.getByText(/No entitlement, mountpoint, or commercial service has been created/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText(/No service on this page is commercially operational/i),
    ).toBeInTheDocument();
  });

  it("copies NTRIP values, reveals the placeholder password, and switches guidance tabs", async () => {
    const user = userEvent.setup();
    renderPage(<PortalNtripPage />);

    const copyServer = screen.getByRole("button", { name: "Copy server address" });
    await user.click(copyServer);
    await waitFor(() => {
      expect(copyServer).toHaveAttribute("data-copy-state", "copied");
    });

    const showPassword = screen.getByRole("button", {
      name: "Show demonstration password",
    });
    expect(screen.queryByText("DEMO-NOT-A-SECRET")).not.toBeInTheDocument();
    await user.click(showPassword);
    expect(
      screen.getByRole("button", { name: "Hide demonstration password" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("DEMO-NOT-A-SECRET")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Technical information" }));
    expect(screen.getByText("Supported RTCM formats")).toBeInTheDocument();
    expect(screen.getByText("Not verified for this account")).toBeInTheDocument();

    await user.click(screen.getByRole("tab", { name: "Connection states" }));
    expect(screen.getByText("Not configured")).toBeInTheDocument();
    expect(screen.getByText("Awaiting connection")).toBeInTheDocument();
    expect(screen.getByText("Connected")).toBeInTheDocument();
    expect(screen.getByText("Disconnected")).toBeInTheDocument();
    expect(screen.getByText("Authentication failed")).toBeInTheDocument();
    expect(screen.getByText("Service unavailable")).toBeInTheDocument();
    expect(screen.getByText("Current state")).toBeInTheDocument();
  });

  it("validates and adds a demonstration device to local state", async () => {
    const user = userEvent.setup();
    renderPage(<PortalDevicesPage />);

    expect(screen.getByText("2 demonstration devices recorded.")).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Add device" }));

    const dialog = screen.getByRole("dialog", { name: "Add demonstration device" });
    await user.click(within(dialog).getByRole("button", { name: "Add device" }));
    expect(within(dialog).getAllByRole("alert")).toHaveLength(5);

    await user.type(within(dialog).getByLabelText("Device name"), "Lagos Test Rover");
    await user.type(within(dialog).getByLabelText("Manufacturer"), "Septentrio");
    await user.type(within(dialog).getByLabelText("Model"), "mosaic-X5");
    await user.type(
      within(dialog).getByLabelText("Receiver type"),
      "Multi-GNSS RTK receiver",
    );
    await user.type(
      within(dialog).getByLabelText("Serial number / identifier"),
      "DEMO-TEST-0003",
    );
    await user.click(within(dialog).getByRole("button", { name: "Add device" }));

    await waitFor(() => {
      expect(
        screen.queryByRole("dialog", { name: "Add demonstration device" }),
      ).not.toBeInTheDocument();
    });
    expect(screen.getByText("3 demonstration devices recorded.")).toBeInTheDocument();
    expect(
      screen.getByRole("heading", { name: "Lagos Test Rover" }),
    ).toBeInTheDocument();
    expect(screen.getAllByText("DEMO-TEST-0003").length).toBeGreaterThanOrEqual(2);
  });

  it("filters usage records and reports an empty view when no session matches", async () => {
    const user = userEvent.setup();
    renderPage(<PortalUsagePage />);

    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("row")).toHaveLength(9);

    await user.type(
      screen.getByLabelText("Search sessions"),
      "DEMO_AUTH_REJECTED",
    );
    expect(within(table).getAllByRole("row")).toHaveLength(2);
    expect(within(table).getByText("DEMO-SESSION-1036")).toBeInTheDocument();

    await user.clear(screen.getByLabelText("Search sessions"));
    await user.type(
      screen.getByLabelText("Search sessions"),
      "NO-SUCH-SESSION",
    );
    expect(screen.getByText("No sessions in this view")).toBeInTheDocument();
    expect(
      screen.getByText(/The underlying records are demonstration data/i),
    ).toBeInTheDocument();
  });

  it("validates and records a support request locally with an explicit confirmation", async () => {
    const user = userEvent.setup();
    renderPage(<PortalSupportPage />);

    await user.click(screen.getByRole("button", { name: "Submit local request" }));
    expect(
      screen.getByText("Enter a subject of at least 6 characters."),
    ).toBeInTheDocument();
    expect(
      screen.getByText("Describe the issue using at least 20 characters."),
    ).toBeInTheDocument();

    await user.type(
      screen.getByLabelText("Subject"),
      "NTRIP stream will not connect",
    );
    await user.type(
      screen.getByLabelText("Description"),
      "The demonstration receiver reports no correction data on the placeholder mountpoint.",
    );
    await user.click(screen.getByRole("button", { name: "Submit local request" }));

    expect(
      await screen.findByText("Demonstration request recorded locally"),
    ).toBeInTheDocument();
    expect(screen.getAllByText("DEMO-CP-0001").length).toBeGreaterThanOrEqual(1);
    expect(
      screen.getByText(/It was not sent to NLGCP support/i),
    ).toBeInTheDocument();
  });

  it("filters the support knowledge base without hiding the local request panel", async () => {
    const user = userEvent.setup();
    renderPage(<PortalSupportPage />);

    await user.click(screen.getByRole("tab", { name: "NTRIP" }));
    expect(
      screen.getByText("How to configure NTRIP on a GNSS receiver"),
    ).toBeInTheDocument();
    expect(
      screen.queryByText("Understanding correction age"),
    ).not.toBeInTheDocument();
    expect(screen.getByText("No local requests")).toBeInTheDocument();
  });

  it("selects a plan for comparison without changing entitlement", async () => {
    const user = userEvent.setup();
    renderPage(<PortalSubscriptionsPage />);

    await user.click(
      screen.getAllByRole("button", { name: "Select for review" })[0],
    );

    expect(screen.getByText("Demonstration plan selection")).toBeInTheDocument();
    expect(
      screen.getByText(/Pricing is to be announced and no subscription/i),
    ).toBeInTheDocument();
    expect(
      screen.getByText("No plan can be purchased here."),
    ).toBeInTheDocument();
  });

  it("validates profile, password, and notification settings as local-only actions", async () => {
    const user = userEvent.setup();
    renderPage(<PortalSettingsPage />);

    await user.clear(screen.getByLabelText("Full name"));
    await user.click(screen.getByRole("button", { name: "Validate profile" }));
    expect(screen.getByText("Full name is required.")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Current password"), "demo-current");
    await user.type(screen.getByLabelText("New password"), "12345678");
    await user.type(screen.getByLabelText("Confirm new password"), "87654321");
    await user.click(screen.getByRole("button", { name: "Check password rules" }));
    expect(screen.getByText("Passwords do not match.")).toBeInTheDocument();

    await user.clear(screen.getByLabelText("Confirm new password"));
    await user.type(screen.getByLabelText("Confirm new password"), "12345678");
    await user.click(screen.getByRole("button", { name: "Check password rules" }));
    expect(screen.getByText("No change was made")).toBeInTheDocument();
    expect(
      screen.getByText(/No password was changed and no credential was transmitted/i),
    ).toBeInTheDocument();

    await user.click(screen.getByLabelText(/Connection alerts/));
    await user.click(screen.getByRole("button", { name: "Save local preferences" }));
    expect(screen.getByText("Local preference update")).toBeInTheDocument();
    expect(
      screen.getByText(/will reset when this page is reloaded/i),
    ).toBeInTheDocument();
  });
});
