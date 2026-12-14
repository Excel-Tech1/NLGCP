import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, describe, expect, it, vi } from "vitest";
import OpsDashboard from "../app/ops-dashboard";
import { MissionControlShell } from "../components/shell/MissionControlShell";
import { NAV_ITEMS } from "../components/shell/nav-config";
import { TelemetryProvider } from "../components/shell/TelemetryProvider";
import { createInitialSnapshot } from "../lib/api/client";

let mockedPathname = "/";

vi.mock("next/navigation", () => ({
  usePathname: () => mockedPathname,
}));

describe("Mission Control application shell, navigation, and safety gates", () => {
  beforeEach(() => {
    mockedPathname = "/";
  });

  it("renders all Mission Control 2.0 workspace navigation sections and highlights active Overview on / and /dashboard", () => {
    const snap = createInitialSnapshot("http://127.0.0.1:8000");
    render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    const nav = screen.getByRole("navigation", { name: "Mission Control Sections" });
    for (const item of NAV_ITEMS) {
      const link = within(nav).getByRole("link", { name: new RegExp(`^${item.label}`) });
      expect(link).toHaveAttribute("href", item.href);
    }

    const overviewLink = within(nav).getByRole("link", { name: /^Overview/ });
    expect(overviewLink).toHaveAttribute("aria-current", "page");
  });

  it("preserves mandatory operational safety notices and E2E-14 SSR text invariants", () => {
    const snap = createInitialSnapshot("http://127.0.0.1:8000");
    const { container } = render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    const html = container.innerHTML;
    expect(html).toContain("OPERATIONAL APPROVAL: FORBIDDEN");
    expect(html).toContain("Reference Stations");
    expect(html).toMatch(/RTCM &amp; NTRIP|RTCM & NTRIP/);
    expect(html).not.toContain("99%");
    expect(html).not.toContain("OPERATIONAL_APPROVED");

    const safetyBar = screen.getByRole("status", { name: "Operational safety restrictions" });
    expect(within(safetyBar).getByText(/BEST = ZERO/)).toBeInTheDocument();
    expect(within(safetyBar).getByText(/VRS_GEOMETRY_ONLY/)).toBeInTheDocument();
  });

  it("supports collapsing the sidebar and toggling auto-refresh pause", async () => {
    const user = userEvent.setup();
    const snap = createInitialSnapshot("http://127.0.0.1:8000");

    render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <div>Shell body</div>
        </MissionControlShell>
      </TelemetryProvider>,
    );

    const collapseBtn = screen.getByRole("button", { name: /Collapse sidebar navigation/i });
    expect(collapseBtn).toHaveAttribute("aria-expanded", "true");
    await user.click(collapseBtn);
    expect(
      screen.getByRole("button", { name: /Expand sidebar navigation/i }),
    ).toHaveAttribute("aria-expanded", "false");

    const autoBtn = screen.getByRole("button", { name: /Auto: Paused/i });
    await user.click(autoBtn);
    expect(screen.getByRole("button", { name: /Auto: 15s/i })).toBeInTheDocument();
  });

  it("highlights sub-routes accurately and separates system, API sync, and stream timestamps", () => {
    mockedPathname = "/dashboard/rtcm";
    const snap = createInitialSnapshot("http://127.0.0.1:8000");

    render(
      <TelemetryProvider autoStart={false} initialSnapshot={snap}>
        <MissionControlShell>
          <div>RTCM view</div>
        </MissionControlShell>
      </TelemetryProvider>,
    );

    // MC-2.0: legacy /dashboard/rtcm highlights its parent workspace.
    const correctionsLink = screen.getByRole("link", { name: /^Correction Services/ });
    expect(correctionsLink).toHaveAttribute("aria-current", "page");
    expect(screen.getByRole("heading", { level: 1, name: "Correction Services" })).toBeInTheDocument();

    expect(screen.getByText("System Time")).toBeInTheDocument();
    expect(screen.getByText("Last API Update")).toBeInTheDocument();
    expect(screen.getByText("Last Data Received")).toBeInTheDocument();
    expect(screen.getByText("READ-ONLY · NO AUTH (LAB)")).toBeInTheDocument();
  });

  it("displays an explicit critical alert when the control-plane API is unreachable", () => {
    const failedSnap = {
      ...createInitialSnapshot("http://127.0.0.1:8000"),
      lastAttemptUtc: "2026-11-29T19:00:00.000Z",
    };

    render(
      <TelemetryProvider autoStart={false} initialSnapshot={failedSnap}>
        <MissionControlShell>
          <OpsDashboard />
        </MissionControlShell>
      </TelemetryProvider>,
    );

    expect(screen.getByRole("alert")).toHaveTextContent(
      "Control-plane API unreachable at http://127.0.0.1:8000",
    );
    expect(screen.getByText("API UNAVAILABLE")).toBeInTheDocument();
    expect(screen.getByText("CONTROL PLANE OFFLINE")).toBeInTheDocument();
  });
});
