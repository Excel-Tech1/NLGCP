"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import {
  demoCustomer,
  demoOrganisation,
} from "../../../lib/portal/demo-data";
import type { NotificationPreferences } from "../../../lib/portal/types";
import { formatAccountType } from "../../../lib/portal/format";
import { PortalIcon } from "../PortalIcon";
import { useDemoPortal } from "../PortalDemoProvider";
import {
  DemoBanner,
  FieldError,
  Notice,
  PageHeader,
  Panel,
  ProvenanceTag,
  StatusChip,
} from "../PortalPrimitives";

interface ProfileForm {
  fullName: string;
  email: string;
  phone: string;
}

interface OrganisationForm {
  name: string;
  registrationNumber: string;
  sector: string;
  country: string;
}

interface PasswordForm {
  currentPassword: string;
  newPassword: string;
  confirmPassword: string;
}

export function PortalSettingsPage() {
  const { preferences, updatePreferences } = useDemoPortal();
  const [profile, setProfile] = useState<ProfileForm>({
    fullName: demoCustomer.fullName,
    email: demoCustomer.email,
    phone: demoCustomer.phone,
  });
  const [organisation, setOrganisation] = useState<OrganisationForm>({
    name: demoOrganisation.name,
    registrationNumber: demoOrganisation.registrationNumber,
    sector: demoOrganisation.sector,
    country: demoOrganisation.country,
  });
  const [profileErrors, setProfileErrors] = useState<Record<string, string>>({});
  const [organisationErrors, setOrganisationErrors] = useState<Record<string, string>>({});
  const [profileMessage, setProfileMessage] = useState<string | null>(null);
  const [organisationMessage, setOrganisationMessage] = useState<string | null>(null);
  const [preferenceMessage, setPreferenceMessage] = useState<string | null>(null);
  const [preferencesDraft, setPreferencesDraft] =
    useState<NotificationPreferences>(preferences);
  const [password, setPassword] = useState<PasswordForm>({
    currentPassword: "",
    newPassword: "",
    confirmPassword: "",
  });
  const [passwordErrors, setPasswordErrors] = useState<Record<string, string>>({});
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null);

  function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors: Record<string, string> = {};
    if (!profile.fullName.trim()) {
      errors.fullName = "Full name is required.";
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(profile.email.trim())) {
      errors.email = "Enter a valid email address.";
    }
    if (profile.phone.trim().length < 7) {
      errors.phone = "Enter a valid phone number.";
    }
    setProfileErrors(errors);
    if (Object.keys(errors).length > 0) {
      setProfileMessage(null);
      return;
    }
    setProfileMessage(
      "Demonstration only: profile fields were validated in this browser and were not saved to a backend.",
    );
  }

  function saveOrganisation(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors: Record<string, string> = {};
    if (!organisation.name.trim()) {
      errors.name = "Organisation name is required.";
    }
    if (!organisation.sector.trim()) {
      errors.sector = "Sector is required.";
    }
    if (!organisation.country.trim()) {
      errors.country = "Country is required.";
    }
    setOrganisationErrors(errors);
    if (Object.keys(errors).length > 0) {
      setOrganisationMessage(null);
      return;
    }
    setOrganisationMessage(
      "Demonstration only: organisation fields were validated in this browser and were not saved to a backend.",
    );
  }

  function savePreferences() {
    updatePreferences(preferencesDraft);
    setPreferenceMessage(
      "Preferences were updated in local demonstration state and will reset when this page is reloaded.",
    );
  }

  function changePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const errors: Record<string, string> = {};
    if (!password.currentPassword) {
      errors.currentPassword = "Current password is required.";
    }
    if (password.newPassword.length < 8) {
      errors.newPassword = "New password must be at least 8 characters.";
    }
    if (password.newPassword !== password.confirmPassword) {
      errors.confirmPassword = "Passwords do not match.";
    }
    setPasswordErrors(errors);
    setPasswordMessage(null);
    if (Object.keys(errors).length > 0) {
      return;
    }
    setPasswordMessage(
      "Password change is not implemented in CP-01. No password was changed and no credential was transmitted.",
    );
  }

  return (
    <div className="cp-page">
      <PageHeader
        eyebrow="Account Settings"
        title="Account and security"
        description="Review profile, organisation, notification, and session settings for the demonstration account."
        meta={
          <>
            <ProvenanceTag label="DEMO DATA" />
            <span>{formatAccountType(demoCustomer.accountType)}</span>
          </>
        }
        actions={
          <Link className="cp-button cp-button--secondary" href="/portal/support">
            Account support
            <PortalIcon name="arrow-right" size={15} />
          </Link>
        }
      />

      <DemoBanner title="No account data is stored">
        Forms validate locally and may show a confirmation, but no profile, password,
        preference, or session change is saved to a server.
      </DemoBanner>

      <div className="cp-settings-grid">
        <Panel
          title="Personal information"
          description="Contact details attached to this demonstration account."
        >
          <form className="cp-form" onSubmit={saveProfile} noValidate>
            <div className="cp-form-grid">
              <div className="cp-field cp-field--full">
                <label htmlFor="settings-name">Full name</label>
                <input
                  id="settings-name"
                  value={profile.fullName}
                  onChange={(event) =>
                    setProfile((current) => ({ ...current, fullName: event.target.value }))
                  }
                  aria-invalid={Boolean(profileErrors.fullName)}
                />
                <FieldError>{profileErrors.fullName}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="settings-email">Email</label>
                <input
                  id="settings-email"
                  type="email"
                  value={profile.email}
                  onChange={(event) =>
                    setProfile((current) => ({ ...current, email: event.target.value }))
                  }
                  aria-invalid={Boolean(profileErrors.email)}
                />
                <FieldError>{profileErrors.email}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="settings-phone">Phone number</label>
                <input
                  id="settings-phone"
                  type="tel"
                  value={profile.phone}
                  onChange={(event) =>
                    setProfile((current) => ({ ...current, phone: event.target.value }))
                  }
                  aria-invalid={Boolean(profileErrors.phone)}
                />
                <FieldError>{profileErrors.phone}</FieldError>
              </div>
            </div>
            <div className="cp-form-actions">
              <span className="cp-form-note">No profile API is connected.</span>
              <button type="submit" className="cp-button cp-button--primary">
                Validate profile
              </button>
            </div>
          </form>
          {profileMessage ? (
            <Notice tone="info" title="Local validation only">
              {profileMessage}
            </Notice>
          ) : null}
        </Panel>

        <Panel
          title="Organisation"
          description="Organisation record associated with the demonstration identity."
        >
          <form className="cp-form" onSubmit={saveOrganisation} noValidate>
            <div className="cp-form-grid">
              <div className="cp-field cp-field--full">
                <label htmlFor="settings-org-name">Organisation name</label>
                <input
                  id="settings-org-name"
                  value={organisation.name}
                  onChange={(event) =>
                    setOrganisation((current) => ({ ...current, name: event.target.value }))
                  }
                  aria-invalid={Boolean(organisationErrors.name)}
                />
                <FieldError>{organisationErrors.name}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="settings-org-registration">Registration number</label>
                <input
                  id="settings-org-registration"
                  value={organisation.registrationNumber}
                  onChange={(event) =>
                    setOrganisation((current) => ({
                      ...current,
                      registrationNumber: event.target.value,
                    }))
                  }
                />
              </div>
              <div className="cp-field">
                <label htmlFor="settings-org-country">Country</label>
                <input
                  id="settings-org-country"
                  value={organisation.country}
                  onChange={(event) =>
                    setOrganisation((current) => ({ ...current, country: event.target.value }))
                  }
                  aria-invalid={Boolean(organisationErrors.country)}
                />
                <FieldError>{organisationErrors.country}</FieldError>
              </div>
              <div className="cp-field cp-field--full">
                <label htmlFor="settings-org-sector">Sector</label>
                <input
                  id="settings-org-sector"
                  value={organisation.sector}
                  onChange={(event) =>
                    setOrganisation((current) => ({ ...current, sector: event.target.value }))
                  }
                  aria-invalid={Boolean(organisationErrors.sector)}
                />
                <FieldError>{organisationErrors.sector}</FieldError>
              </div>
            </div>
            <div className="cp-form-actions">
              <span className="cp-form-note">Demonstration organisation record.</span>
              <button type="submit" className="cp-button cp-button--primary">
                Validate organisation
              </button>
            </div>
          </form>
          {organisationMessage ? (
            <Notice tone="info" title="Local validation only">
              {organisationMessage}
            </Notice>
          ) : null}
        </Panel>
      </div>

      <Panel
        title="Account security"
        description="Password and session controls are intentionally disabled in this frontend prototype."
      >
        <div className="cp-security-layout">
          <form className="cp-form" onSubmit={changePassword} noValidate>
            <div className="cp-form-grid">
              <div className="cp-field cp-field--full">
                <label htmlFor="settings-current-password">Current password</label>
                <input
                  id="settings-current-password"
                  type="password"
                  autoComplete="current-password"
                  value={password.currentPassword}
                  onChange={(event) =>
                    setPassword((current) => ({
                      ...current,
                      currentPassword: event.target.value,
                    }))
                  }
                  aria-invalid={Boolean(passwordErrors.currentPassword)}
                />
                <FieldError>{passwordErrors.currentPassword}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="settings-new-password">New password</label>
                <input
                  id="settings-new-password"
                  type="password"
                  autoComplete="new-password"
                  value={password.newPassword}
                  onChange={(event) =>
                    setPassword((current) => ({
                      ...current,
                      newPassword: event.target.value,
                    }))
                  }
                  aria-invalid={Boolean(passwordErrors.newPassword)}
                />
                <FieldError>{passwordErrors.newPassword}</FieldError>
              </div>
              <div className="cp-field">
                <label htmlFor="settings-confirm-password">Confirm new password</label>
                <input
                  id="settings-confirm-password"
                  type="password"
                  autoComplete="new-password"
                  value={password.confirmPassword}
                  onChange={(event) =>
                    setPassword((current) => ({
                      ...current,
                      confirmPassword: event.target.value,
                    }))
                  }
                  aria-invalid={Boolean(passwordErrors.confirmPassword)}
                />
                <FieldError>{passwordErrors.confirmPassword}</FieldError>
              </div>
            </div>
            <div className="cp-form-actions">
              <span className="cp-form-note">
                No password hashing or credential service exists in CP-01.
              </span>
              <button type="submit" className="cp-button cp-button--secondary">
                Check password rules
              </button>
            </div>
          </form>
          <Notice tone="warning" title="Password changes are disabled">
            <p>
              CP-01 is a frontend prototype. Real authentication, password hashing,
              role-based access control, secure credential storage, session management,
              audit logging, and TLS must be implemented before production use.
            </p>
          </Notice>
          {passwordMessage ? (
            <Notice tone="info" title="No change was made">
              {passwordMessage}
            </Notice>
          ) : null}
        </div>
      </Panel>

      <div className="cp-settings-grid">
        <Panel
          title="Notification preferences"
          description="Local preferences only; no notification delivery service is connected."
        >
          <div className="cp-checkbox-list">
            {(
              [
                ["serviceNotices", "Service notices", "Correction availability and service changes."],
                ["connectionAlerts", "Connection alerts", "NTRIP connection and authentication events."],
                ["supportUpdates", "Support updates", "Local support request status changes."],
                ["productAnnouncements", "Product announcements", "Research and product updates."],
              ] as const
            ).map(([key, label, description]) => (
              <label className="cp-checkbox-row" key={key}>
                <input
                  type="checkbox"
                  checked={preferencesDraft[key]}
                  onChange={(event) =>
                    setPreferencesDraft((current) => ({
                      ...current,
                      [key]: event.target.checked,
                    }))
                  }
                />
                <span>
                  <span className="cp-checkbox-label">{label}</span>
                  <span className="cp-checkbox-description">{description}</span>
                </span>
              </label>
            ))}
          </div>
          <div className="cp-form-actions">
            <span className="cp-form-note">Stored in memory only.</span>
            <button
              type="button"
              className="cp-button cp-button--primary"
              onClick={savePreferences}
            >
              Save local preferences
            </button>
          </div>
          {preferenceMessage ? (
            <Notice tone="info" title="Local preference update">
              {preferenceMessage}
            </Notice>
          ) : null}
        </Panel>

        <Panel
          title="Session management"
          description="Authentication is not implemented, so no customer session can be listed or revoked."
        >
          <div className="cp-table-wrap">
            <table className="cp-table">
              <thead>
                <tr>
                  <th scope="col">Session</th>
                  <th scope="col">Context</th>
                  <th scope="col">Status</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <th scope="row">This browser</th>
                  <td>Prototype preview</td>
                  <td>
                    <StatusChip tone="neutral">unauthenticated</StatusChip>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <p className="cp-panel-note">
            No authenticated customer session exists. Exiting returns to the prototype
            login screen and does not terminate a real session.
          </p>
          <Link className="cp-button cp-button--secondary cp-button--full" href="/login">
            Exit prototype
          </Link>
        </Panel>
      </div>
    </div>
  );
}
