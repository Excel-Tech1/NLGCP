/**
 * Minimal web-container liveness route (AUD-01).
 *
 * Deliberately outside the supervisor proxy matcher: the Docker
 * healthcheck probes ``GET /health`` directly on the web container, and
 * gating it behind the root page would make container health depend on
 * redirect behaviour. Returns a fixed minimal payload — no data, no
 * configuration, no version detail. External ``/health`` traffic still
 * terminates at NGINX's exact ``location = /health`` (FastAPI), which
 * takes precedence over the web ``location /`` proxy.
 */
export const runtime = "nodejs";
export const dynamic = "force-dynamic";

export function GET(): Response {
  return Response.json({ status: "ok" });
}
