import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";

/**
 * Mission Control Azure/Fluent 2 token contract.
 *
 * Guards the design-token layer in app/style.css: Segoe-first Fluent font
 * stacks, Fluent 2 brand/neutral/status colours, the Body 1 (14px/20px)
 * base type, and the legacy alias wiring components depend on. The
 * Customer Portal stylesheet must stay on its own scoped tokens.
 */
// Vitest runs with apps/web as cwd; jsdom rewrites import.meta.url away
// from the file: scheme, so resolve from cwd instead.
const styleCss = readFileSync(join(process.cwd(), "app/style.css"), "utf8");
const customerCss = readFileSync(
  join(process.cwd(), "app/(customer)/customer-portal.css"),
  "utf8",
);

describe("Mission Control Fluent 2 design tokens", () => {
  it("uses the Fluent Segoe-first font stacks", () => {
    expect(styleCss).toContain('"Segoe UI Variable Text"');
    expect(styleCss).toContain('"Segoe UI Variable Display"');
    expect(styleCss).toContain('"Segoe UI Web (West European)"');
    expect(styleCss).not.toContain('"Source Sans 3"');
    expect(styleCss).toContain('"Cascadia Code"');
  });

  it("defines Fluent 2 brand, neutral and status colours", () => {
    expect(styleCss).toContain("--color-brand-background: #0f6cbd");
    expect(styleCss).toContain("--color-brand-background-hover: #115ea3");
    expect(styleCss).toContain("--color-neutral-foreground-1: #242424");
    expect(styleCss).toContain("--color-neutral-background-3: #f5f5f5");
    expect(styleCss).toContain("--color-neutral-stroke-1: #d1d1d1");
    expect(styleCss).toContain("--color-status-success: #107c10");
    expect(styleCss).toContain("--color-status-danger: #c50f1f");
  });

  it("runs the Fluent type ramp at compact portal density", () => {
    expect(styleCss).toContain("--font-size-body-1: 14px");
    expect(styleCss).toContain("--line-height-body-1: 20px");
    expect(styleCss).toContain("--font-size-caption-1: 12px");
    expect(styleCss).toContain("--font-weight-semibold: 600");
    expect(styleCss).toContain("font-size: var(--font-size-body-1)");
  });

  it("keeps legacy aliases wired to the Fluent values", () => {
    expect(styleCss).toContain("--accent: var(--color-brand-background)");
    expect(styleCss).toContain("--mc-text-primary: var(--color-neutral-foreground-1)");
    expect(styleCss).toContain("--mc-border: var(--color-neutral-stroke-1)");
    expect(styleCss).toContain("--radius-medium: 4px");
    expect(styleCss).toContain("--spacing-m: 12px");
  });

  it("does not restyle the Customer Portal scoped tokens", () => {
    expect(customerCss).toContain("--accent: #111111");
    expect(customerCss).toContain("--vanilla-orange: #e8a13b");
    expect(customerCss).not.toContain("--color-brand-background");
  });
});
