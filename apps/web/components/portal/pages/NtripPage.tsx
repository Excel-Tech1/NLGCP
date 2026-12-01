"use client";

import { useState } from "react";
import {
  connectionStateDefinitions,
  demoNtripConnection,
  demoNtripCredential,
  demoSessions,
} from "../../../lib/portal/demo-data";
import {
  formatDuration,
  formatPortalDateTime,
} from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import {
  CopyButton,
  DemoBanner,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
  toneForConnectionState,
} from "../PortalPrimitives";

type NtripTab = "setup" | "technical" | "states";

const SETUP_STEPS = [
  "Open the receiver or controller communication settings.",
  "Select the NTRIP client option.",
  "Enter the server address.",
  "Enter the port.",
  "Enter the assigned mountpoint.",
  "Enter the username and password.",
  "Connect and verify that RTCM correction data is arriving.",
  "Confirm the rover solution state and correction age in receiver telemetry.",
];

export function PortalNtripPage() {
  const [activeTab, setActiveTab] = useState<NtripTab>("setup");
  const [showPassword, setShowPassword] = useState(false);
  const lastSession = demoSessions[0];

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="NTRIP Connection"
        title="Connection configuration"
        description="Review the placeholder NTRIP settings and the steps required to configure a compatible GNSS receiver."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <ProvenanceTag label="NOT CONNECTED" />
            <span>No live session telemetry is attached</span>
          </>
        }
        actions={
          <a className="cp-button cp-button--secondary" href="#receiver-setup">
            Receiver setup
            <PortalIcon name="arrow-right" size={15} />
          </a>
        }
      />

      <DemoBanner title="Placeholder credentials only">
        The server, mountpoint, username, and password shown here are fabricated
        demonstration values. Never enter a real password into this prototype.
      </DemoBanner>

      <div className="cp-connection-grid">
        <Panel
          title="Connection status"
          description="Only confirmed NTRIP session telemetry may report an active connection."
        >
          <div className="cp-connection-state">
            <div>
              <StatusChip tone={toneForConnectionState(demoNtripConnection.state)}>
                {demoNtripConnection.state.replaceAll("_", " ").toLowerCase()}
              </StatusChip>
              <p className="cp-connection-state-title">
                {demoNtripConnection.telemetryAvailable
                  ? "Session telemetry is available."
                  : "Session telemetry is not available."}
              </p>
              <p className="cp-connection-state-copy">
                {demoNtripConnection.detail}
              </p>
            </div>
            <div className="cp-connection-signal" aria-hidden="true">
              <span />
              <span />
              <span />
              <span />
            </div>
          </div>
          <dl className="cp-connection-summary cp-connection-summary--compact">
            <div>
              <dt>Last successful session</dt>
              <dd className="cp-mono">
                {demoNtripConnection.lastSuccessfulSessionId ?? "NONE RECORDED"}
              </dd>
            </div>
            <div>
              <dt>Latest demonstration session</dt>
              <dd className="cp-mono">{lastSession.id}</dd>
            </div>
            <div>
              <dt>Latest session duration</dt>
              <dd>{formatDuration(lastSession.durationSeconds)}</dd>
            </div>
          </dl>
          <p className="cp-panel-note">
            A configured server, username, or account status does not prove that a
            receiver is connected.
          </p>
        </Panel>

        <Panel
          title="Connection details"
          description="Placeholder settings for receiver configuration."
        >
          <div className="cp-credential-list">
            <div className="cp-credential-row">
              <div>
                <p className="cp-fact-label">Server address</p>
                <p className="cp-credential-value cp-mono">{demoNtripCredential.server}</p>
              </div>
              <CopyButton value={demoNtripCredential.server} label="server address" />
            </div>
            <div className="cp-credential-row">
              <div>
                <p className="cp-fact-label">Port</p>
                <p className="cp-credential-value cp-mono">{demoNtripCredential.port}</p>
              </div>
              <CopyButton value={demoNtripCredential.port} label="port" />
            </div>
            <div className="cp-credential-row">
              <div>
                <p className="cp-fact-label">Mountpoint</p>
                <p className="cp-credential-value cp-mono">{demoNtripCredential.mountpoint}</p>
              </div>
              <CopyButton value={demoNtripCredential.mountpoint} label="mountpoint" />
            </div>
            <div className="cp-credential-row">
              <div>
                <p className="cp-fact-label">Username</p>
                <p className="cp-credential-value cp-mono">{demoNtripCredential.username}</p>
              </div>
              <CopyButton value={demoNtripCredential.username} label="username" />
            </div>
            <div className="cp-credential-row">
              <div>
                <p className="cp-fact-label">Password</p>
                <p className="cp-credential-value cp-mono">
                  {showPassword ? demoNtripCredential.passwordPlaceholder : "••••••••••••••••"}
                </p>
              </div>
              <div className="cp-credential-actions">
                <button
                  type="button"
                  className="cp-copy-button"
                  onClick={() => setShowPassword((current) => !current)}
                  aria-label={showPassword ? "Hide demonstration password" : "Show demonstration password"}
                  aria-pressed={showPassword}
                >
                  <PortalIcon name={showPassword ? "eye-off" : "eye"} size={14} />
                  <span>{showPassword ? "Hide" : "Show"}</span>
                </button>
                <CopyButton
                  value={demoNtripCredential.passwordPlaceholder}
                  label="demonstration password"
                />
              </div>
            </div>
          </div>
          <Notice tone="warning" title="Never use real credentials here">
            <p>
              CP-01 has no credential store, authentication service, or secure
              provisioning path. Treat every value on this page as synthetic.
            </p>
          </Notice>
        </Panel>
      </div>

      <section className="cp-tabs-panel" id="receiver-setup" aria-label="NTRIP guidance">
        <div className="cp-tab-list" role="tablist" aria-label="NTRIP information">
          <button
            type="button"
            role="tab"
            id="ntrip-tab-setup"
            aria-selected={activeTab === "setup"}
            aria-controls="ntrip-panel-setup"
            className={`cp-tab${activeTab === "setup" ? " cp-tab--active" : ""}`}
            onClick={() => setActiveTab("setup")}
          >
            Receiver setup
          </button>
          <button
            type="button"
            role="tab"
            id="ntrip-tab-technical"
            aria-selected={activeTab === "technical"}
            aria-controls="ntrip-panel-technical"
            className={`cp-tab${activeTab === "technical" ? " cp-tab--active" : ""}`}
            onClick={() => setActiveTab("technical")}
          >
            Technical information
          </button>
          <button
            type="button"
            role="tab"
            id="ntrip-tab-states"
            aria-selected={activeTab === "states"}
            aria-controls="ntrip-panel-states"
            className={`cp-tab${activeTab === "states" ? " cp-tab--active" : ""}`}
            onClick={() => setActiveTab("states")}
          >
            Connection states
          </button>
        </div>

        {activeTab === "setup" ? (
          <div
            className="cp-tab-panel"
            role="tabpanel"
            id="ntrip-panel-setup"
            aria-labelledby="ntrip-tab-setup"
          >
            <div className="cp-setup-grid">
              <div>
                <p className="cp-overline">Generic receiver workflow</p>
                <h2 className="cp-section-title">Configure NTRIP on a GNSS receiver</h2>
                <p className="cp-section-copy">
                  Menu names vary by manufacturer. The sequence below describes the
                  information a compatible receiver or controller will normally require.
                </p>
                <ol className="cp-step-list">
                  {SETUP_STEPS.map((step, index) => (
                    <li key={step}>
                      <span className="cp-step-number">{String(index + 1).padStart(2, "0")}</span>
                      <span>{step}</span>
                    </li>
                  ))}
                </ol>
              </div>
              <aside className="cp-setup-aside">
                <p className="cp-overline">After connecting</p>
                <ul className="cp-check-list">
                  <li>RTCM correction data is arriving.</li>
                  <li>The receiver reports a changing correction age.</li>
                  <li>The rover solution state is observed in receiver telemetry.</li>
                  <li>FIX is not treated as proof of accuracy without independent checks.</li>
                </ul>
                <p className="cp-panel-note">
                  CP-01 does not provide live NTRIP service or certified receiver
                  compatibility.
                </p>
              </aside>
            </div>
          </div>
        ) : null}

        {activeTab === "technical" ? (
          <div
            className="cp-tab-panel"
            role="tabpanel"
            id="ntrip-panel-technical"
            aria-labelledby="ntrip-tab-technical"
          >
            <div className="cp-technical-grid">
              <div>
                <p className="cp-fact-label">Supported RTCM formats</p>
                <p className="cp-technical-value">Not verified for this account</p>
                <p className="cp-technical-note">
                  No mountpoint or correction entitlement is provisioned. Do not infer
                  message support from the product name.
                </p>
              </div>
              <div>
                <p className="cp-fact-label">Correction age</p>
                <p className="cp-technical-value">Unavailable</p>
                <p className="cp-technical-note">
                  Correction age must come from receiver telemetry. It is not inferred
                  from account or connection status.
                </p>
              </div>
              <div>
                <p className="cp-fact-label">Receiver compatibility</p>
                <p className="cp-technical-value">Not certified</p>
                <p className="cp-technical-note">
                  Confirm NTRIP client support, RTCM message support, and tracked signals
                  against manufacturer documentation.
                </p>
              </div>
              <div>
                <p className="cp-fact-label">NTRIP version</p>
                <p className="cp-technical-value">Placeholder only</p>
                <p className="cp-technical-note">
                  The demonstration settings do not represent a live caster
                  configuration.
                </p>
              </div>
            </div>
            <div className="cp-table-wrap">
              <table className="cp-table">
                <thead>
                  <tr>
                    <th scope="col">Latest demonstration session</th>
                    <th scope="col">Mountpoint</th>
                    <th scope="col">Started</th>
                    <th scope="col">Duration</th>
                    <th scope="col">Result</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td className="cp-mono">{lastSession.id}</td>
                    <td className="cp-mono">{lastSession.mountpoint}</td>
                    <td>{formatPortalDateTime(lastSession.startedAt)}</td>
                    <td>{formatDuration(lastSession.durationSeconds)}</td>
                    <td>{lastSession.result.replaceAll("_", " ").toLowerCase()}</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        ) : null}

        {activeTab === "states" ? (
          <div
            className="cp-tab-panel"
            role="tabpanel"
            id="ntrip-panel-states"
            aria-labelledby="ntrip-tab-states"
          >
            <ul className="cp-state-reference">
              {connectionStateDefinitions.map((definition) => (
                <li key={definition.state}>
                  <StatusChip tone={toneForConnectionState(definition.state)}>
                    {definition.label}
                  </StatusChip>
                  <p>{definition.description}</p>
                  {definition.state === demoNtripConnection.state ? (
                    <span className="cp-current-state">Current state</span>
                  ) : null}
                </li>
              ))}
            </ul>
          </div>
        ) : null}
      </section>
    </div>
  );
}
