"use client";

import Link from "next/link";
import { demoCorrectionServices } from "../../../lib/portal/demo-data";
import { PortalIcon } from "../PortalIcon";
import { useDemoPortal } from "../PortalDemoProvider";
import {
  DemoBanner,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
  toneForAvailability,
} from "../PortalPrimitives";

const AVAILABILITY_LEGEND = [
  { label: "Available", tone: "success" as const },
  { label: "Experimental", tone: "warning" as const },
  { label: "Unavailable", tone: "error" as const },
  { label: "Not provisioned", tone: "neutral" as const },
  { label: "Research only", tone: "info" as const },
];

export function PortalCorrectionsPage() {
  const { selectedServiceId, selectService } = useDemoPortal();
  const selected = demoCorrectionServices.find(
    (service) => service.id === selectedServiceId,
  );

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Corrections"
        title="Correction services"
        description="Explore the correction pathways described for NLGCP and the evidence attached to each service in this prototype."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>No service on this page is commercially operational</span>
          </>
        }
        actions={
          <Link className="cp-button cp-button--secondary" href="/portal/ntrip">
            NTRIP setup
            <PortalIcon name="arrow-right" size={15} />
          </Link>
        }
      />

      <DemoBanner title="Commercial status is deliberately conservative">
        Service names and descriptions are product-design placeholders. Availability,
        mountpoints, RTCM formats, and coverage are not provisioned for this customer
        account.
      </DemoBanner>

      <div className="cp-availability-legend" aria-label="Availability legend">
        <span className="cp-availability-legend-title">Availability key</span>
        {AVAILABILITY_LEGEND.map((item) => (
          <StatusChip key={item.label} tone={item.tone}>
            {item.label}
          </StatusChip>
        ))}
      </div>

      {selected ? (
        <Notice tone="info" title="Service selected for evaluation">
          <p>
            <strong>{selected.name}</strong> is selected in local demonstration state.
            No entitlement, mountpoint, or commercial service has been created.
          </p>
        </Notice>
      ) : null}

      <section className="cp-service-catalog" aria-label="Correction service catalogue">
        {demoCorrectionServices.map((service) => {
          const isSelected = selectedServiceId === service.id;
          return (
            <label
              className={`cp-service-option${isSelected ? " cp-service-option--selected" : ""}`}
              key={service.id}
            >
              <input
                className="cp-radio-input"
                type="radio"
                name="correction-service"
                value={service.id}
                checked={isSelected}
                onChange={() => selectService(service.id)}
              />
              <span className="cp-radio-mark" aria-hidden="true" />
              <div className="cp-service-option-content">
                <div className="cp-service-option-header">
                  <div>
                    <p className="cp-overline">{service.abbreviation}</p>
                    <h2 className="cp-service-option-title">{service.name}</h2>
                  </div>
                  <div className="cp-service-option-status">
                    <StatusChip tone={toneForAvailability(service.availability)}>
                      {service.availability.replaceAll("_", " ").toLowerCase()}
                    </StatusChip>
                    <ProvenanceTag label={service.provenance} />
                  </div>
                </div>

                <p className="cp-service-option-description">{service.description}</p>

                <div className="cp-service-facts">
                  <div>
                    <span className="cp-fact-label">Mountpoint</span>
                    <span className="cp-fact-value cp-mono">
                      {service.mountpoint ?? "Not provisioned"}
                    </span>
                  </div>
                  <div>
                    <span className="cp-fact-label">RTCM formats</span>
                    <span className="cp-fact-value">
                      {service.rtcmFormats.length
                        ? service.rtcmFormats.join(", ")
                        : "Not verified"}
                    </span>
                  </div>
                  <div>
                    <span className="cp-fact-label">Commercial class</span>
                    <span className="cp-fact-value">
                      {service.availability === "EXPERIMENTAL"
                        ? "Experimental / research"
                        : service.availability === "UNAVAILABLE"
                          ? "Not offered"
                          : "Not provisioned"}
                    </span>
                  </div>
                </div>

                <div className="cp-service-detail-grid">
                  <div>
                    <p className="cp-fact-label">Coverage</p>
                    <p className="cp-service-note">{service.coverage}</p>
                  </div>
                  <div>
                    <p className="cp-fact-label">Service limitations</p>
                    <ul className="cp-limitation-list">
                      {service.limitations.map((limitation) => (
                        <li key={limitation}>{limitation}</li>
                      ))}
                    </ul>
                  </div>
                </div>
              </div>
            </label>
          );
        })}
      </section>

      <Panel
        title="Service comparison"
        description="A compact comparison of the same records. Empty fields are intentional and are not inferred."
      >
        <div className="cp-table-wrap">
          <table className="cp-table">
            <thead>
              <tr>
                <th scope="col">Service</th>
                <th scope="col">Availability</th>
                <th scope="col">Mountpoint</th>
                <th scope="col">RTCM</th>
                <th scope="col">Coverage evidence</th>
                <th scope="col">Commercial status</th>
              </tr>
            </thead>
            <tbody>
              {demoCorrectionServices.map((service) => (
                <tr key={service.id}>
                  <th scope="row">{service.name}</th>
                  <td>
                    <StatusChip tone={toneForAvailability(service.availability)}>
                      {service.availability.replaceAll("_", " ").toLowerCase()}
                    </StatusChip>
                  </td>
                  <td className="cp-mono">{service.mountpoint ?? "NOT PROVISIONED"}</td>
                  <td>{service.rtcmFormats.length ? service.rtcmFormats.join(", ") : "NOT VERIFIED"}</td>
                  <td>{service.coverage}</td>
                  <td>Not commercially operational</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>

      <div className="cp-callout-row">
        <div>
          <p className="cp-overline">Technical boundary</p>
          <p className="cp-callout-title">Correction availability is not inferred.</p>
          <p className="cp-callout-copy">
            Selecting a service does not create a stream, credential, or entitlement.
            Customer provisioning, receiver validation, and service approval remain
            outside CP-01.
          </p>
        </div>
        <Link className="cp-button cp-button--secondary" href="/portal/support">
          Ask about availability
        </Link>
      </div>
    </div>
  );
}
