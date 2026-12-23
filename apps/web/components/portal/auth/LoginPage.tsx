"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { PortalIcon } from "../PortalIcon";
import { FieldError, Notice } from "../PortalPrimitives";
import { AuthShell } from "./AuthShell";

export function PortalLoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [showPassword, setShowPassword] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [prototypeMessage, setPrototypeMessage] = useState(false);

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const nextErrors: Record<string, string> = {};
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      nextErrors.email = "Enter a valid email address.";
    }
    if (!password) {
      nextErrors.password = "Password is required.";
    }
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }
    setPrototypeMessage(true);
  }

  return (
    <AuthShell
      eyebrow="Customer sign in"
      title="Welcome back"
      description="Sign in to review your correction services and NTRIP configuration."
      footer={
        <p>
          New to NLGCP? <Link href="/register">Create an account</Link>
        </p>
      }
    >
      {prototypeMessage ? (
        <Notice tone="warning" title="Authentication is not implemented">
          <p>
            This was a frontend validation only. No account was looked up and no
            session was created.
          </p>
          <Link className="cp-button cp-button--primary cp-button--full" href="/portal">
            Continue to demonstration portal
            <PortalIcon name="arrow-right" size={15} />
          </Link>
        </Notice>
      ) : null}

      <form className="cp-form" onSubmit={handleSubmit} noValidate>
        <div className="cp-field">
          <label htmlFor="login-email">Email</label>
          <input
            id="login-email"
            type="email"
            autoComplete="email"
            value={email}
            onChange={(event) => setEmail(event.target.value)}
            aria-invalid={Boolean(errors.email)}
            aria-describedby={errors.email ? "login-email-error" : undefined}
            placeholder="you@example.com"
          />
          <FieldError>{errors.email}</FieldError>
        </div>
        <div className="cp-field">
          <label htmlFor="login-password">Password</label>
          <div className="cp-password-field">
            <input
              id="login-password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              value={password}
              onChange={(event) => setPassword(event.target.value)}
              aria-invalid={Boolean(errors.password)}
              aria-describedby={errors.password ? "login-password-error" : undefined}
              placeholder="Demonstration only"
            />
            <button
              type="button"
              className="cp-icon-button"
              onClick={() => setShowPassword((current) => !current)}
              aria-label={showPassword ? "Hide password" : "Show password"}
              aria-pressed={showPassword}
            >
              <PortalIcon name={showPassword ? "eye-off" : "eye"} size={16} />
            </button>
          </div>
          <FieldError>{errors.password}</FieldError>
        </div>
        <div className="cp-auth-options">
          <label className="cp-inline-checkbox">
            <input
              type="checkbox"
              checked={remember}
              onChange={(event) => setRemember(event.target.checked)}
            />
            <span>Remember me</span>
          </label>
          <Link href="/forgot-password">Forgot password?</Link>
        </div>
        <button type="submit" className="cp-button cp-button--primary cp-button--full">
          Sign in
          <PortalIcon name="arrow-right" size={15} />
        </button>
      </form>
    </AuthShell>
  );
}
