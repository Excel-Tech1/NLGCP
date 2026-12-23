"use client";

/**
 * Lazy single-endpoint hook for the 2026 programme views (Architecture
 * Explorer, Experiment Centre, Software Rover, infrastructure probes).
 * Fetches once on mount (and on refresh()) through the same abort-safe,
 * GET-only client as the telemetry snapshot; failures surface as an explicit
 * unavailable state rather than fabricated data.
 */

import { useCallback, useEffect, useState } from "react";
import { fetchEndpoint } from "./client";
import type { EndpointResult } from "./types";

export interface UseEndpoint<T> {
  result: EndpointResult<T> | null;
  loading: boolean;
  refresh: () => void;
}

export function useEndpoint<T>(path: string): UseEndpoint<T> {
  const [state, setState] = useState<{ nonce: number; pathKey: string; result: EndpointResult<T> } | null>(null);
  const [nonce, setNonce] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    void fetchEndpoint<T>(path, { signal: controller.signal }).then((r) => {
      if (!controller.signal.aborted) {
        setState({ nonce, pathKey: path, result: r });
      }
    });
    return () => controller.abort();
  }, [path, nonce]);

  const refresh = useCallback(() => setNonce((n) => n + 1), []);
  const fresh = state !== null && state.nonce === nonce && state.pathKey === path;

  return { result: fresh ? state.result : null, loading: !fresh, refresh };
}
