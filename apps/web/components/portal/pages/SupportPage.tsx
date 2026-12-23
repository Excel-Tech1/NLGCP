"use client";

import { useMemo, useState, type FormEvent } from "react";
import {
  demoKnowledgeArticles,
  demoSessions,
  supportCategories,
} from "../../../lib/portal/demo-data";
import type {
  SupportCategory,
  SupportPriority,
  SupportTicketInput,
} from "../../../lib/portal/types";
import {
  formatIssueCategory,
  formatPortalDateTime,
  formatPriority,
} from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import { useDemoPortal } from "../PortalDemoProvider";
import {
  DemoBanner,
  EmptyState,
  FieldError,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
} from "../PortalPrimitives";

type KnowledgeFilter = "ALL" | "NTRIP" | "RTK" | "RECEIVERS" | "TROUBLESHOOTING";

const INITIAL_FORM: SupportTicketInput = {
  category: "NTRIP_CONNECTION",
  priority: "NORMAL",
  subject: "",
  description: "",
  relatedDeviceId: "",
  relatedSessionId: "",
};

export function PortalSupportPage() {
  const { devices, tickets, submitSupportTicket } = useDemoPortal();
  const [form, setForm] = useState<SupportTicketInput>({ ...INITIAL_FORM });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [pending, setPending] = useState(false);
  const [confirmation, setConfirmation] = useState<string | null>(null);
  const [knowledgeFilter, setKnowledgeFilter] = useState<KnowledgeFilter>("ALL");

  const visibleArticles = useMemo(
    () =>
      knowledgeFilter === "ALL"
        ? demoKnowledgeArticles
        : demoKnowledgeArticles.filter(
            (article) => article.category === knowledgeFilter,
          ),
    [knowledgeFilter],
  );

  function update<K extends keyof SupportTicketInput>(
    field: K,
    value: SupportTicketInput[K],
  ) {
    setForm((current) => ({ ...current, [field]: value }));
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors: Record<string, string> = {};
    if (form.subject.trim().length < 6) {
      nextErrors.subject = "Enter a subject of at least 6 characters.";
    }
    if (form.description.trim().length < 20) {
      nextErrors.description = "Describe the issue using at least 20 characters.";
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPending(true);
    window.setTimeout(() => {
      const ticket = submitSupportTicket(form);
      setConfirmation(ticket.reference);
      setForm({ ...INITIAL_FORM });
      setPending(false);
    }, 260);
  }

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Support Centre"
        title="Technical support"
        description="Prepare a support request and browse practical guidance for NTRIP and RTK workflows."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>Requests stay in local browser state</span>
          </>
        }
      />

      <DemoBanner title="No support backend is connected">
        Submitting this form creates a local demonstration record only. No ticket is
        transmitted, no email is sent, and no service-level response is promised.
      </DemoBanner>

      {confirmation ? (
        <Notice tone="success" title="Demonstration request recorded locally">
          <p>
            Reference <strong className="cp-mono">{confirmation}</strong> was created in
            this browser session. It was not sent to NLGCP support.
          </p>
          <button
            type="button"
            className="cp-text-button"
            onClick={() => setConfirmation(null)}
          >
            Submit another request
          </button>
        </Notice>
      ) : null}

      <div className="cp-support-grid">
        <Panel
          title="Create a support request"
          description="Required fields are validated locally before the demonstration request is recorded."
        >
          <form className="cp-form" onSubmit={handleSubmit} noValidate>
            <div className="cp-form-grid">
              <div className="cp-field">
                <label htmlFor="support-category">Issue category</label>
                <select
                  id="support-category"
                  value={form.category}
                  onChange={(event) =>
                    update("category", event.target.value as SupportCategory)
                  }
                >
                  {supportCategories.map((category) => (
                    <option value={category.value} key={category.value}>
                      {category.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="cp-field">
                <label htmlFor="support-priority">Priority</label>
                <select
                  id="support-priority"
                  value={form.priority}
                  onChange={(event) =>
                    update("priority", event.target.value as SupportPriority)
                  }
                >
                  <option value="LOW">Low</option>
                  <option value="NORMAL">Normal</option>
                  <option value="HIGH">High</option>
                  <option value="URGENT">Urgent</option>
                </select>
              </div>
              <div className="cp-field cp-field--full">
                <label htmlFor="support-subject">Subject</label>
                <input
                  id="support-subject"
                  value={form.subject}
                  onChange={(event) => update("subject", event.target.value)}
                  aria-invalid={Boolean(errors.subject)}
                  aria-describedby={errors.subject ? "support-subject-error" : undefined}
                  placeholder="Short summary of the issue"
                />
                <FieldError>{errors.subject}</FieldError>
              </div>
              <div className="cp-field cp-field--full">
                <label htmlFor="support-description">Description</label>
                <textarea
                  id="support-description"
                  rows={6}
                  value={form.description}
                  onChange={(event) => update("description", event.target.value)}
                  aria-invalid={Boolean(errors.description)}
                  aria-describedby={
                    errors.description ? "support-description-error" : undefined
                  }
                  placeholder="Describe what happened, what you expected, and any receiver or session details."
                />
                <FieldError>{errors.description}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="support-device">Related device (optional)</label>
                <select
                  id="support-device"
                  value={form.relatedDeviceId}
                  onChange={(event) => update("relatedDeviceId", event.target.value)}
                >
                  <option value="">No device selected</option>
                  {devices.map((device) => (
                    <option value={device.id} key={device.id}>
                      {device.name} · {device.serialNumber}
                    </option>
                  ))}
                </select>
              </div>
              <div className="cp-field">
                <label htmlFor="support-session">Related NTRIP session (optional)</label>
                <select
                  id="support-session"
                  value={form.relatedSessionId}
                  onChange={(event) => update("relatedSessionId", event.target.value)}
                >
                  <option value="">No session selected</option>
                  {demoSessions.map((session) => (
                    <option value={session.id} key={session.id}>
                      {session.id} · {session.result.replaceAll("_", " ").toLowerCase()}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="cp-form-actions">
              <span className="cp-form-note">
                Demonstration-only submission. Do not include secrets or personal data.
              </span>
              <button type="submit" className="cp-button cp-button--primary" disabled={pending}>
                {pending ? "Recording locally…" : "Submit local request"}
              </button>
            </div>
          </form>
        </Panel>

        <Panel
          title="Your local requests"
          description="Requests created during this browser session."
        >
          {tickets.length === 0 ? (
            <EmptyState
              title="No local requests"
              description="Submit the form to create a demonstration support record. Nothing is sent to a backend."
            />
          ) : (
            <ul className="cp-ticket-list">
              {tickets.map((ticket) => (
                <li key={ticket.id}>
                  <div className="cp-ticket-heading">
                    <span className="cp-mono">{ticket.reference}</span>
                    <StatusChip tone="info">{ticket.status.toLowerCase()}</StatusChip>
                  </div>
                  <p className="cp-strong">{ticket.subject}</p>
                  <p className="cp-muted">
                    {formatIssueCategory(ticket.category)} ·{" "}
                    {formatPriority(ticket.priority)} priority
                  </p>
                  <div className="cp-ticket-meta">
                    <span>{formatPortalDateTime(ticket.createdAt)}</span>
                    <ProvenanceTag label={ticket.provenance} />
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Panel>
      </div>

      <section className="cp-knowledge" aria-labelledby="knowledge-title">
        <div className="cp-section-header">
          <div>
            <p className="cp-overline">Knowledge base</p>
            <h2 className="cp-section-title" id="knowledge-title">
              Practical guidance
            </h2>
            <p className="cp-section-copy">
              Generic receiver and RTK guidance. Manufacturer menus and supported
              messages vary.
            </p>
          </div>
          <ProvenanceTag label="DEMO DATA" />
        </div>
        <div className="cp-filter-tabs" role="tablist" aria-label="Knowledge categories">
          {(
            [
              ["ALL", "All"],
              ["NTRIP", "NTRIP"],
              ["RTK", "RTK"],
              ["RECEIVERS", "Receivers"],
              ["TROUBLESHOOTING", "Troubleshooting"],
            ] as const
          ).map(([value, label]) => (
            <button
              key={value}
              type="button"
              role="tab"
              aria-selected={knowledgeFilter === value}
              className={`cp-filter-tab${knowledgeFilter === value ? " cp-filter-tab--active" : ""}`}
              onClick={() => setKnowledgeFilter(value)}
            >
              {label}
            </button>
          ))}
        </div>
        <div className="cp-article-list">
          {visibleArticles.map((article) => (
            <details className="cp-article" key={article.id}>
              <summary>
                <span>
                  <span className="cp-article-category">{article.category}</span>
                  <span className="cp-article-title">{article.title}</span>
                  <span className="cp-article-summary">{article.summary}</span>
                </span>
                <PortalIcon name="chevron-down" size={18} />
              </summary>
              <div className="cp-article-body">
                {article.body.map((paragraph) => (
                  <p key={paragraph}>{paragraph}</p>
                ))}
                <ProvenanceTag label={article.provenance} />
              </div>
            </details>
          ))}
        </div>
      </section>
    </div>
  );
}
