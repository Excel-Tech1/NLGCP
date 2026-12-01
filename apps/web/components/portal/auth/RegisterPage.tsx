"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import type { AccountType } from "../../../lib/portal/types";
import { PortalIcon } from "../PortalIcon";
import { FieldError, Notice } from "../PortalPrimitives";
import { AuthShell } from "./AuthShell";

export function PortalRegisterPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [phone, setPhone] = useState("");
  const [organisationName, setOrganisationName] = useState("");
  const [accountType, setAccountType] = useState<AccountType>("INDIVIDUAL_SURVEYOR");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [termsAccepted, setTermsAccepted] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [prototypeMessage, setPrototypeMessage] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors: Record<string, string> = {};
    if (!fullName.trim()) {
      nextErrors.fullName = "Full name is required.";
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Enter a valid email address.";
    }
    if (phone.trim().length < 7) {
      nextErrors.phone = "Enter a valid phone number.";
    }
    if (password.length < 8) {
      nextErrors.password = "Password must be at least 8 characters.";
    }
    if (password !== confirmPassword) {
      nextErrors.confirmPassword = "Passwords do not match.";
    }
    if (!termsAccepted) {
      nextErrors.terms = "Accept the prototype terms to continue.";
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPrototypeMessage(true);
  }

  return (
    <AuthShell
      eyebrow="Create account"
      title="Request customer access"
      description="Preview the registration experience for individual surveyors and organisations."
      footer={
        <p>
          Already have an account? <Link href="/login">Sign in</Link>
        </p>
      }
    >
      {prototypeMessage ? (
        <Notice tone="warning" title="No account was created">
          <p>
            Registration is a frontend prototype. This form did not create an account,
            send an email, or persist any personal data.
          </p>
          <Link className="cp-button cp-button--primary cp-button--full" href="/portal">
            Open demonstration portal
            <PortalIcon name="arrow-right" size={15} />
          </Link>
        </Notice>
      ) : null}

      <form className="cp-form" onSubmit={handleSubmit} noValidate>
        <div className="cp-form-grid">
          <div className="cp-field cp-field--full">
            <label htmlFor="register-name">Full name</label>
            <input
              id="register-name"
              value={fullName}
              onChange={(event) => setFullName(event.target.value)}
              aria-invalid={Boolean(errors.fullName)}
              autoComplete="name"
            />
            <FieldError>{errors.fullName}</FieldError>
          </div>
          <div className="cp-field">
            <label htmlFor="register-email">Email</label>
            <input
              id="register-email"
              type="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(errors.email)}
              autoComplete="email"
            />
            <FieldError>{errors.email}</FieldError>
          </div>
          <div className="cp-field">
            <label htmlFor="register-phone">Phone number</label>
            <input
              id="register-phone"
              type="tel"
              value={phone}
              onChange={(event) => setPhone(event.target.value)}
              aria-invalid={Boolean(errors.phone)}
              autoComplete="tel"
            />
            <FieldError>{errors.phone}</FieldError>
          </div>
          <div className="cp-field cp-field--full">
            <label htmlFor="register-organisation">Organisation name (optional)</label>
            <input
              id="register-organisation"
              value={organisationName}
              onChange={(event) => setOrganisationName(event.target.value)}
              autoComplete="organization"
            />
          </div>
          <fieldset className="cp-field cp-field--full cp-fieldset">
            <legend>Account type</legend>
            <label className="cp-radio-row">
              <input
                type="radio"
                name="account-type"
                value="INDIVIDUAL_SURVEYOR"
                checked={accountType === "INDIVIDUAL_SURVEYOR"}
                onChange={() => setAccountType("INDIVIDUAL_SURVEYOR")}
              />
              <span>
                <strong>Individual surveyor</strong>
                <span>For a single surveyor or field crew.</span>
              </span>
            </label>
            <label className="cp-radio-row">
              <input
                type="radio"
                name="account-type"
                value="ORGANISATION"
                checked={accountType === "ORGANISATION"}
                onChange={() => setAccountType("ORGANISATION")}
              />
              <span>
                <strong>Organisation</strong>
                <span>For a survey firm, network operator, or research team.</span>
              </span>
            </label>
          </fieldset>
          <div className="cp-field">
            <label htmlFor="register-password">Password</label>
            <input
              id="register-password"
              type="password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={Boolean(errors.password)}
              autoComplete="new-password"
            />
            <FieldError>{errors.password}</FieldError>
          </div>
          <div className="cp-field">
            <label htmlFor="register-confirm-password">Confirm password</label>
            <input
              id="register-confirm-password"
              type="password"
              value={confirmPassword}
              onChange={(event) => setConfirmPassword(event.target.value)}
              aria-invalid={Boolean(errors.confirmPassword)}
              autoComplete="new-password"
            />
            <FieldError>{errors.confirmPassword}</FieldError>
          </div>
        </div>
        <label className="cp-inline-checkbox cp-terms">
          <input
            type="checkbox"
            checked={termsAccepted}
            onChange={(event) => setTermsAccepted(event.target.checked)}
            aria-invalid={Boolean(errors.terms)}
          />
          <span>
            I understand this is a frontend prototype and no account or service will be
            created.
          </span>
        </label>
        <FieldError>{errors.terms}</FieldError>
        <button type="submit" className="cp-button cp-button--primary cp-button--full">
          Submit registration
          <PortalIcon name="arrow-right" size={15} />
        </button>
      </form>
    </AuthShell>
  );
}
