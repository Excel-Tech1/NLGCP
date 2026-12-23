import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import { AppChrome } from "../components/shell/AppChrome";
import { PortalForgotPasswordPage } from "../components/portal/auth/ForgotPasswordPage";
import { PortalLoginPage } from "../components/portal/auth/LoginPage";
import { PortalRegisterPage } from "../components/portal/auth/RegisterPage";

let mockedPathname = "/login";

vi.mock("next/navigation", () => ({
  usePathname: () => mockedPathname,
}));

vi.mock("../components/shell/MissionControlShell", () => ({
  MissionControlShell: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="mission-control-shell">{children}</div>
  ),
}));

vi.mock("../components/shell/TelemetryProvider", () => ({
  TelemetryProvider: ({ children }: { children: React.ReactNode }) => (
    <div data-testid="telemetry-provider">{children}</div>
  ),
}));

describe("Customer portal authentication prototypes", () => {
  it("validates login fields and confirms that no authentication occurred", async () => {
    const user = userEvent.setup();
    render(<PortalLoginPage />);

    expect(
      screen.getByText(/Authentication, account creation, password reset/i),
    ).toBeInTheDocument();

    await user.click(screen.getByRole("button", { name: /Sign in/ }));
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Password is required.")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Email"), "surveyor@example.com");
    await user.type(screen.getByLabelText("Password"), "prototype-only");
    await user.click(screen.getByRole("button", { name: /Sign in/ }));

    expect(screen.getByText("Authentication is not implemented")).toBeInTheDocument();
    expect(
      screen.getByText(/No account was looked up and no session was created/i),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: /Continue to demonstration portal/ }),
    ).toHaveAttribute("href", "/portal");
  });

  it("validates registration and confirms no account was created", async () => {
    const user = userEvent.setup();
    render(<PortalRegisterPage />);

    await user.click(screen.getByRole("button", { name: /Submit registration/ }));
    expect(screen.getByText("Full name is required.")).toBeInTheDocument();
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();
    expect(screen.getByText("Password must be at least 8 characters.")).toBeInTheDocument();
    expect(
      screen.getByText("Accept the prototype terms to continue."),
    ).toBeInTheDocument();

    await user.type(screen.getByLabelText("Full name"), "Demo Surveyor");
    await user.type(screen.getByLabelText("Email"), "surveyor@example.com");
    await user.type(screen.getByLabelText("Phone number"), "+2348000000000");
    await user.type(screen.getByLabelText("Password"), "prototype-only");
    await user.type(screen.getByLabelText("Confirm password"), "prototype-only");
    await user.click(screen.getByRole("checkbox", { name: /I understand/ }));
    await user.click(screen.getByRole("button", { name: /Submit registration/ }));

    expect(screen.getByText("No account was created")).toBeInTheDocument();
    expect(
      screen.getByText(/did not create an account, send an email, or persist/i),
    ).toBeInTheDocument();
  });

  it("validates password reset requests and confirms that no email was sent", async () => {
    const user = userEvent.setup();
    render(<PortalForgotPasswordPage />);

    await user.click(screen.getByRole("button", { name: /Request reset link/ }));
    expect(screen.getByText("Enter a valid email address.")).toBeInTheDocument();

    await user.type(screen.getByLabelText("Email address"), "surveyor@example.com");
    await user.click(screen.getByRole("button", { name: /Request reset link/ }));

    expect(screen.getByText("No reset email was sent")).toBeInTheDocument();
    expect(
      screen.getByText(/No email was sent and no password was changed/i),
    ).toBeInTheDocument();
  });
});

describe("AppChrome customer route separation", () => {
  it.each(["/portal", "/portal/ntrip", "/login", "/register", "/forgot-password"])(
    "renders standalone children at %s without the Operations Centre shell",
    (pathname) => {
      mockedPathname = pathname;
      render(
        <AppChrome>
          <div>Standalone customer route</div>
        </AppChrome>,
      );

      expect(screen.getByText("Standalone customer route")).toBeInTheDocument();
      expect(screen.queryByTestId("telemetry-provider")).not.toBeInTheDocument();
      expect(screen.queryByTestId("mission-control-shell")).not.toBeInTheDocument();
    },
  );

  it("keeps the Operations Centre shell for dashboard routes", () => {
    mockedPathname = "/dashboard/rtcm";
    render(
      <AppChrome>
        <div>Operations route</div>
      </AppChrome>,
    );

    expect(screen.getByTestId("telemetry-provider")).toBeInTheDocument();
    expect(screen.getByTestId("mission-control-shell")).toBeInTheDocument();
    expect(screen.getByText("Operations route")).toBeInTheDocument();
  });
});
