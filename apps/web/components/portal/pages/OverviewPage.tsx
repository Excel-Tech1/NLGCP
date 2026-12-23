"use client";

import Link from "next/link";
import {
  demoCorrectionServices,
  demoCustomer,
  demoNtripConnection,
  demoNtripCredential,
  demoOrganisation,
  demoRecentActivity,
  demoSessions,
  demoSubscription,
} from "../../../lib/portal/demo-data";
import {
  formatDuration,
  formatPortalDate,
  formatPortalDateTime,
} from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import { useDemoPortal } from "../PortalDemoProvider";
import {
  DemoBanner,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
  toneForAvailability,
  toneForConnectionState,
  toneForDeviceStatus,
} from "../PortalPrimitives";

function activityTone(kind: string): "success" | "warning" | "error" | "neutral" {
  if (kind === "CONNECTION_ERROR") {
    return "error";
  }
  if (kind === "SERVICE") {
    return "warning";
  }
  if (kind === "NTRIP_SESSION") {
    return "success";
  }
  return "neutral";
}

export function PortalOverviewPage() {
  const { devices } = useDemoPortal();
  const firstName = demoCustomer.fullName.split(" ")[0];
  const lastSession = demoSessions[0];
  const connectedDevices = devices.filter((device) => device.status === "CONNECTED").length;

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Overview"
        title={`Good morning, ${firstName}.`}
        description="Your GNSS correction services at a glance."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>Prototype account · no live correction service</span>
          </>
        }
        actions={
          <>
            <Link className="cp-button cp-button--secondary" href="/portal/corrections">
              Review services
            </Link>
            <Link className="cp-button cp-button--primary" href="/portal/ntrip">
              View NTRIP details
              <PortalIcon name="arrow-right" size={15} />
            </Link>
          </>
        }
      />

      <DemoBanner />

      <section className="cp-summary-strip" aria-label="Account summary">
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Account status</p>
          <p className="cp-summary-value">
            <StatusChip tone="success">{demoCustomer.status.toLowerCase()}</StatusChip>
          </p>
          <p className="cp-summary-meta">Demonstration identity</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Subscription</p>
          <p className="cp-summary-value cp-summary-value--strong">
            {demoSubscription.planName}
          </p>
          <p className="cp-summary-meta">Placeholder entitlement</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Valid until</p>
          <p className="cp-summary-value cp-mono">
            {formatPortalDate(demoSubscription.validUntil)}
          </p>
          <p className="cp-summary-meta">Renewal {formatPortalDate(demoSubscription.renewalDate)}</p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Registered devices</p>
          <p className="cp-summary-value cp-summary-value--number">{devices.length}</p>
          <p className="cp-summary-meta">
            {connectedDevices} connected · local demo state
          </p>
        </div>
        <div className="cp-summary-cell">
          <p className="cp-summary-label">Available services</p>
          <p className="cp-summary-value cp-summary-value--number">0</p>
          <p className="cp-summary-meta">3 not provisioned or unavailable</p>
        </div>
      </section>

      <div className="cp-overview-grid">
        <Panel
          title="Correction services"
          description="Entitlements are shown exactly as recorded in the demonstration account."
          action={
            <Link className="cp-inline-link" href="/portal/corrections">
              Compare services
              <PortalIcon name="arrow-right" size={14} />
            </Link>
          }
        >
          <ul className="cp-service-list">
            {demoCorrectionServices.map((service) => (
              <li className="cp-service-list-row" key={service.id}>
                <div className="cp-service-list-main">
                  <div className="cp-service-list-title">
                    <span>{service.name}</span>
                    <ProvenanceTag label={service.provenance} />
                  </div>
                  <p>{service.description}</p>
                </div>
                <div className="cp-service-list-side">
                  <StatusChip tone={toneForAvailability(service.availability)}>
                    {service.availability.replaceAll("_", " ").toLowerCase()}
                  </StatusChip>
                  <span className="cp-service-mountpoint cp-mono">
                    {service.mountpoint ?? "No mountpoint"}
                  </span>
                </div>
              </li>
            ))}
          </ul>
        </Panel>

        <Panel
          title="NTRIP connection"
          description="Connection state is not inferred from account status."
          action={
            <Link className="cp-inline-link" href="/portal/ntrip">
              Details
              <PortalIcon name="arrow-right" size={14} />
            </Link>
          }
        >
          <dl className="cp-connection-summary">
            <div>
              <dt>Server</dt>
              <dd className="cp-mono">{demoNtripCredential.server}</dd>
            </div>
            <div>
              <dt>Port</dt>
              <dd className="cp-mono">{demoNtripCredential.port}</dd>
            </div>
            <div>
              <dt>Mountpoint</dt>
              <dd className="cp-mono">{demoNtripCredential.mountpoint}</dd>
            </div>
            <div>
              <dt>Connection status</dt>
              <dd>
                <StatusChip tone={toneForConnectionState(demoNtripConnection.state)}>
                  {demoNtripConnection.state.replaceAll("_", " ").toLowerCase()}
                </StatusChip>
              </dd>
            </div>
            <div>
              <dt>Last successful session</dt>
              <dd className="cp-mono">
                {demoNtripConnection.lastSuccessfulSessionId ?? "NOT RECORDED"}
              </dd>
            </div>
          </dl>
          <p className="cp-panel-note">
            {demoNtripConnection.detail}
          </p>
          <Link className="cp-button cp-button--secondary cp-button--full" href="/portal/ntrip">
            View connection details
          </Link>
        </Panel>
      </div>

      <div className="cp-overview-grid">
        <Panel
          title="Registered devices"
          description="Equipment records held in local demonstration state."
          action={
            <Link className="cp-inline-link" href="/portal/devices">
              Manage devices
              <PortalIcon name="arrow-right" size={14} />
            </Link>
          }
        >
          {devices.length === 0 ? (
            <p className="cp-panel-note">No demonstration devices are registered.</p>
          ) : (
            <ul className="cp-device-compact-list">
              {devices.map((device) => (
                <li key={device.id}>
                  <span className="cp-device-compact-icon" aria-hidden="true">
                    <PortalIcon name="devices" size={18} />
                  </span>
                  <div className="cp-device-compact-copy">
                    <p className="cp-device-compact-name">{device.name}</p>
                    <p className="cp-device-compact-meta">
                      {device.manufacturer} {device.model} ·{" "}
                      <span className="cp-mono">{device.serialNumber}</span>
                    </p>
                  </div>
                  <StatusChip tone={toneForDeviceStatus(device.status)}>
                    {device.status.replaceAll("_", " ").toLowerCase()}
                  </StatusChip>
                </li>
              ))}
            </ul>
          )}
        </Panel>

        <Panel
          title="Recent activity"
          description="Sessions, account events, and connection errors from the demo record."
          action={
            <Link className="cp-inline-link" href="/portal/usage">
              Usage history
              <PortalIcon name="arrow-right" size={14} />
            </Link>
          }
        >
          <ul className="cp-activity-list">
            {demoRecentActivity.slice(0, 5).map((event) => (
              <li key={event.id}>
                <span
                  className={`cp-activity-dot cp-activity-dot--${activityTone(event.kind)}`}
                  aria-hidden="true"
                />
                <div className="cp-activity-copy">
                  <div className="cp-activity-heading">
                    <p>{event.title}</p>
                    <ProvenanceTag label={event.provenance} />
                  </div>
                  <p className="cp-activity-detail">{event.detail}</p>
                  <p className="cp-activity-time">
                    {formatPortalDateTime(event.occurredAt)}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </Panel>
      </div>

      <div className="cp-overview-footer">
        <div>
          <p className="cp-overline">Organisation</p>
          <p className="cp-strong">{demoOrganisation.name}</p>
          <p className="cp-muted">
            {demoOrganisation.sector} · {demoOrganisation.country}
          </p>
        </div>
        <div>
          <p className="cp-overline">Latest demonstration session</p>
          <p className="cp-strong cp-mono">{lastSession.id}</p>
          <p className="cp-muted">
            {formatDuration(lastSession.durationSeconds)} ·{" "}
            {formatPortalDate(lastSession.startedAt)}
          </p>
        </div>
        <Link className="cp-inline-link" href="/portal/support">
          Contact support
          <PortalIcon name="arrow-right" size={14} />
        </Link>
      </div>
    </div>
  );
}
