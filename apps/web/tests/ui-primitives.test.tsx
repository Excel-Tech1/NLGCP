import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { AlertNotice } from "../components/ui/AlertNotice";
import { DataTable, type DataTableColumn } from "../components/ui/DataTable";
import { KpiTile } from "../components/ui/KpiTile";
import { Panel } from "../components/ui/Panel";
import { ProvenanceBadge } from "../components/ui/ProvenanceBadge";
import { StatusBadge } from "../components/ui/StatusBadge";

interface SampleRow {
  id: string;
  count: number;
}

const COLUMNS: ReadonlyArray<DataTableColumn<SampleRow>> = [
  { key: "id", header: "Station", sortValue: (r) => r.id, render: (r) => r.id },
  {
    key: "count",
    header: "Frames",
    align: "right",
    sortValue: (r) => r.count,
    render: (r) => r.count,
  },
];

describe("Reusable Mission Control UI primitives", () => {
  it("renders StatusBadge and ProvenanceBadge with explicit semantic attributes", () => {
    render(
      <div>
        <StatusBadge state="BLOCKED" label="STAGE B BLOCKED" />
        <ProvenanceBadge provenance="SYNTHETIC" />
      </div>,
    );

    const status = screen.getByText("STAGE B BLOCKED").closest("[data-status-state]");
    expect(status).toHaveAttribute("data-status-state", "BLOCKED");
    const prov = screen.getByText("SYNTHETIC").closest("[data-provenance]");
    expect(prov).toHaveAttribute("data-provenance", "SYNTHETIC");
  });

  it("renders honest NOT AVAILABLE state on KpiTile when value is missing", () => {
    render(<KpiTile label="Live Correction Age" value={null} status="UNKNOWN" />);
    expect(screen.getByText("Live Correction Age")).toBeInTheDocument();
    expect(screen.getByText("NOT AVAILABLE")).toBeInTheDocument();
    expect(screen.getByText("UNKNOWN")).toBeInTheDocument();
  });

  it("supports loading, error, empty, and sortable states in DataTable", async () => {
    const user = userEvent.setup();
    const { rerender } = render(
      <DataTable
        caption="Test table"
        columns={COLUMNS}
        rows={[]}
        rowKey={(r) => r.id}
        loading={true}
      />,
    );
    expect(screen.getByText("Loading telemetry...")).toBeInTheDocument();

    rerender(
      <DataTable
        caption="Test table"
        columns={COLUMNS}
        rows={[]}
        rowKey={(r) => r.id}
        errorMessage="HTTP 503 Service Unavailable"
      />,
    );
    expect(screen.getByText("HTTP 503 Service Unavailable")).toBeInTheDocument();

    rerender(
      <DataTable
        caption="Test table"
        columns={COLUMNS}
        rows={[]}
        rowKey={(r) => r.id}
        emptyMessage="No active sessions"
      />,
    );
    expect(screen.getByText("No active sessions")).toBeInTheDocument();

    rerender(
      <DataTable
        caption="Test table"
        columns={COLUMNS}
        rows={[
          { id: "ULAG", count: 12 },
          { id: "ABUZ", count: 45 },
        ]}
        rowKey={(r) => r.id}
      />,
    );

    const sortStationBtn = screen.getByRole("button", { name: /Station/i });
    await user.click(sortStationBtn);
    const cellsAsc = screen.getAllByRole("cell");
    expect(cellsAsc[0]).toHaveTextContent("ABUZ");

    await user.click(sortStationBtn);
    const cellsDesc = screen.getAllByRole("cell");
    expect(cellsDesc[0]).toHaveTextContent("ULAG");
  });

  it("uses appropriate ARIA roles on AlertNotice and Panel", () => {
    render(
      <Panel title="RTCM Telemetry" headingId="panel-rtcm">
        <AlertNotice
          tone="critical"
          title="API Unreachable"
          message="Control plane is offline."
        />
      </Panel>,
    );

    expect(screen.getByRole("region", { name: "RTCM Telemetry" })).toBeInTheDocument();
    expect(screen.getByRole("alert")).toHaveTextContent("API Unreachable");
  });
});
