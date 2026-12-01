"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { PortalIcon } from "../PortalIcon";
import { FieldError, Notice } from "../PortalPrimitives";
import { AuthShell } from "./AuthShell";

export function PortalForgotPasswordPage() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState("");
  const [submitted, setSubmitted] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      setSubmitted(false);
      return;
    }
    setError("");
    setSubmitted(true);
  }

  return (
    <AuthShell
      eyebrow="Password reset"
      title="Reset access"
      description="Preview the password-reset request flow for the customer portal."
      footer={
        <p>
          Return to <Link href="/login">sign in</Link>
        </p>
      }
    >
      {submitted ? (
        <Notice tone="warning" title="No reset email was sent">
          <p>
            Password reset is not implemented in CP-01. No email was sent and no
            password was changed.
          </p>
          <Link className="cp-button cp-button--primary cp-button--full" href="/login">
            Back to sign in
          </Link>
        </Notice>
      ) : (
        <form className="cp-form" onSubmit={handleSubmit} noValidate>
          <div className="cp-field">
            <label htmlFor="forgot-email">Email address</label>
            <input
              id="forgot-email"
              type="email"
              autoComplete="email"
              value={email}
              onChange={(event) => setEmail(event.target.value)}
              aria-invalid={Boolean(error)}
              aria-describedby={error ? "forgot-email-error" : undefined}
              placeholder="you@example.com"
            />
            <FieldError>{error}</FieldError>
          </div>
          <button type="submit" className="cp-button cp-button--primary cp-button--full">
            Request reset link
            <PortalIcon name="arrow-right" size={15} />
          </button>
        </form>
      )}
    </AuthShell>
  );
}
