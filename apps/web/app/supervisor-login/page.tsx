import type { Metadata } from "next";

export const metadata: Metadata = {
  title: "Supervisor sign-in — NLGCP Mission Control",
  robots: { index: false, follow: false },
};

/**
 * Supervisor sign-in for the Mission Control dashboard. This is the
 * operator surface (it can reach gated control actions through the
 * server-side control proxy), distinct from the customer-portal demo
 * login at /login. The password is verified server-side against a
 * PBKDF2 hash (NLGCP_SUPERVISOR_PASSWORD_HASH); no credential is ever
 * held by the browser beyond the resulting httpOnly session cookie.
 */
export default async function SupervisorLoginPage({
  searchParams,
}: {
  searchParams: Promise<{ error?: string; next?: string }>;
}) {
  const { error, next } = await searchParams;
  return (
    <main
      style={{
        minHeight: "100vh",
        display: "grid",
        placeItems: "center",
        padding: "1.5rem",
        background: "#f4f4f2",
        color: "#171717",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <section
        style={{
          width: "100%",
          maxWidth: "22rem",
          background: "#fff",
          border: "1px solid #d9d9d4",
          borderRadius: "0.5rem",
          padding: "1.75rem",
        }}
      >
        <h1 style={{ fontSize: "1.25rem", margin: "0 0 0.5rem" }}>
          Supervisor sign-in
        </h1>
        <p style={{ margin: "0 0 1.25rem", color: "#525252", fontSize: "0.9rem" }}>
          Mission Control is an operator surface. Enter the supervisor
          password to continue.
        </p>
        {error ? (
          <p
            role="alert"
            style={{
              margin: "0 0 1rem",
              padding: "0.6rem 0.75rem",
              border: "1px solid #b91c1c",
              borderRadius: "0.375rem",
              color: "#991b1b",
              background: "#fef2f2",
              fontSize: "0.9rem",
            }}
          >
            Sign-in failed. Check the password and try again.
          </p>
        ) : null}
        <form method="post" action="/api/supervisor/login">
          {next ? <input type="hidden" name="next" value={next} /> : null}
          <label
            htmlFor="supervisor-password"
            style={{ display: "block", fontSize: "0.9rem", marginBottom: "0.375rem" }}
          >
            Supervisor password
          </label>
          <input
            id="supervisor-password"
            name="password"
            type="password"
            autoComplete="current-password"
            required
            style={{
              width: "100%",
              boxSizing: "border-box",
              padding: "0.55rem 0.7rem",
              border: "1px solid #a3a3a0",
              borderRadius: "0.375rem",
              fontSize: "1rem",
              marginBottom: "1rem",
            }}
          />
          <button
            type="submit"
            style={{
              width: "100%",
              padding: "0.6rem 0.7rem",
              border: "0",
              borderRadius: "0.375rem",
              background: "#171717",
              color: "#fff",
              fontSize: "1rem",
              cursor: "pointer",
            }}
          >
            Sign in
          </button>
        </form>
        <p style={{ margin: "1.25rem 0 0", color: "#737373", fontSize: "0.8rem" }}>
          Session lasts 8 hours. Access is limited to the supervisor
          surface; customer portal accounts are separate.
        </p>
      </section>
    </main>
  );
}
