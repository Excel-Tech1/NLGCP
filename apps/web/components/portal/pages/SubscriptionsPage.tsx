"use client";

import { useState } from "react";
import Link from "next/link";
import {
  demoPlanOptions,
  demoRecentActivity,
  demoSubscription,
} from "../../../lib/portal/demo-data";
import { formatPortalDate, formatPortalDateTime } from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import {
  DemoBanner,
  EmptyState,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
} from "../PortalPrimitives";

export function PortalSubscriptionsPage() {
  const [selectedPlanId, setSelectedPlanId] = useState<string | null>(null);
  const selectedPlan = demoPlanOptions.find((plan) => plan.id === selectedPlanId);
  const subscriptionEvents = demoRecentActivity.filter(
    (event) => event.kind === "SUBSCRIPTION",
  );

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Subscriptions"
        title="Plan and entitlement"
        description="Review the placeholder subscription record and compare intended plan tiers."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>No billing integration or commercial pricing</span>
          </>
        }
        actions={
          <Link className="cp-button cp-button--secondary" href="/portal/support">
            Billing support
            <PortalIcon name="arrow-right" size={15} />
          </Link>
        }
      />

      <DemoBanner title="Placeholder commercial record">
        The current plan, validity dates, device limit, and payment history are
        demonstration values. No payment processor or production subscription service
        is connected.
      </DemoBanner>

      {selectedPlan ? (
        <Notice tone="info" title="Demonstration plan selection">
          <p>
            <strong>{selectedPlan.name}</strong> is selected for comparison only.
            Pricing is to be announced and no subscription, invoice, or entitlement was
            changed.
          </p>
        </Notice>
      ) : null}

      <Panel
        title="Current subscription"
        description="The only subscription record attached to this demonstration account."
        action={
          <StatusChip tone="success">{demoSubscription.statusLabel.toLowerCase()}</StatusChip>
        }
      >
        <div className="cp-subscription-layout">
          <div className="cp-subscription-primary">
            <p className="cp-overline">Current plan</p>
            <h2 className="cp-subscription-title">{demoSubscription.planName}</h2>
            <p className="cp-section-copy">{demoSubscription.description}</p>
            <div className="cp-subscription-dates">
              <div>
                <p className="cp-fact-label">Valid from</p>
                <p className="cp-mono">{formatPortalDate(demoSubscription.validFrom)}</p>
              </div>
              <div>
                <p className="cp-fact-label">Valid until</p>
                <p className="cp-mono">{formatPortalDate(demoSubscription.validUntil)}</p>
              </div>
              <div>
                <p className="cp-fact-label">Renewal date</p>
                <p className="cp-mono">{formatPortalDate(demoSubscription.renewalDate)}</p>
              </div>
              <div>
                <p className="cp-fact-label">Device limit</p>
                <p>{demoSubscription.deviceLimit} demonstration devices</p>
              </div>
            </div>
          </div>
          <div className="cp-subscription-services">
            <p className="cp-fact-label">Services recorded on this plan</p>
            <ul className="cp-list">
              {demoSubscription.includedServices.map((service) => (
                <li key={service}>{service}</li>
              ))}
            </ul>
            <p className="cp-panel-note">
              Service names on the plan are intent descriptions, not provisioned
              entitlements.
            </p>
          </div>
        </div>
      </Panel>

      <section className="cp-plan-section" aria-labelledby="plan-comparison-title">
        <div className="cp-section-header">
          <div>
            <p className="cp-overline">Plan comparison</p>
            <h2 className="cp-section-title" id="plan-comparison-title">
              Intended subscription tiers
            </h2>
            <p className="cp-section-copy">
              These are product-design placeholders. No tier is purchasable and no
              commercial price has been approved.
            </p>
          </div>
          <ProvenanceTag label="DEMO DATA" />
        </div>
        <div className="cp-plan-grid">
          {demoPlanOptions.map((plan) => (
            <article
              className={`cp-plan${selectedPlanId === plan.id ? " cp-plan--selected" : ""}`}
              key={plan.id}
            >
              <div className="cp-plan-header">
                <p className="cp-overline">{plan.audience}</p>
                <h3>{plan.name}</h3>
                <p className="cp-plan-price">{plan.priceLabel}</p>
              </div>
              <p className="cp-plan-description">{plan.description}</p>
              <p className="cp-fact-label">Device allowance</p>
              <p className="cp-plan-device-limit">{plan.deviceLimit}</p>
              <ul className="cp-list cp-plan-features">
                {plan.features.map((feature) => (
                  <li key={feature}>{feature}</li>
                ))}
              </ul>
              <ProvenanceTag label={plan.provenance} />
              <button
                type="button"
                className="cp-button cp-button--secondary cp-button--full"
                onClick={() => setSelectedPlanId(plan.id)}
              >
                {selectedPlanId === plan.id ? "Selected for review" : "Select for review"}
              </button>
            </article>
          ))}
        </div>
      </section>

      <div className="cp-overview-grid">
        <Panel
          title="Payment history"
          description="No billing provider is connected in CP-01."
        >
          <EmptyState
            title="No payment history"
            description="Invoices and payment receipts will appear here only after a billing integration is approved and connected."
          />
        </Panel>
        <Panel
          title="Subscription events"
          description="Demonstration activity related to account entitlement."
        >
          {subscriptionEvents.length === 0 ? (
            <EmptyState
              title="No subscription events"
              description="No subscription event is recorded in the demonstration activity feed."
            />
          ) : (
            <ul className="cp-timeline">
              {subscriptionEvents.map((event) => (
                <li key={event.id}>
                  <span className="cp-timeline-time cp-mono">
                    {formatPortalDateTime(event.occurredAt)}
                  </span>
                  <div>
                    <p className="cp-strong">{event.title}</p>
                    <p className="cp-muted">{event.detail}</p>
                  </div>
                  <ProvenanceTag label={event.provenance} />
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <div className="cp-callout-row">
        <div>
          <p className="cp-overline">CP-01 boundary</p>
          <p className="cp-callout-title">No plan can be purchased here.</p>
          <p className="cp-callout-copy">
            Payment integration, invoices, renewals, and entitlement changes are outside
            this milestone. Contact support for account questions in the prototype.
          </p>
        </div>
        <Link className="cp-button cp-button--secondary" href="/portal/support">
          Contact support
        </Link>
      </div>
    </div>
  );
}
