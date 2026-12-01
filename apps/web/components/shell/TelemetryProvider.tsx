"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { createInitialSnapshot, fetchDashboardSnapshot } from "../../lib/api/client";
import {
  API_POLL_INTERVAL_MS,
  API_STALE_THRESHOLD_MS,
  getApiBaseUrl,
} from "../../lib/api/config";
import {
  classifyApiConnectivity,
  classifyOverallPlatformStatus,
  getStalenessInfo,
  type OverallSystemAssessment,
} from "../../lib/api/status";
import type { SystemState, TelemetrySnapshot } from "../../lib/api/types";

export interface TelemetryContextValue {
  snapshot: TelemetrySnapshot;
  apiState: SystemState;
  platformAssessment: OverallSystemAssessment;
  isInitialLoading: boolean;
  isRefreshing: boolean;
  pollingEnabled: boolean;
  pollIntervalMs: number;
  isStale: boolean;
  staleAgeMs: number | null;
  nowMs: number | null;
  refreshNow: () => Promise<void>;
  togglePolling: () => void;
}

const TelemetryContext = createContext<TelemetryContextValue | null>(null);

export interface TelemetryProviderProps {
  children: ReactNode;
  pollIntervalMs?: number;
  staleThresholdMs?: number;
  autoStart?: boolean;
  initialSnapshot?: TelemetrySnapshot;
}

export function TelemetryProvider({
  children,
  pollIntervalMs = API_POLL_INTERVAL_MS,
  staleThresholdMs = API_STALE_THRESHOLD_MS,
  autoStart = true,
  initialSnapshot,
}: TelemetryProviderProps) {
  const [snapshot, setSnapshot] = useState<TelemetrySnapshot>(
    () => initialSnapshot ?? createInitialSnapshot(getApiBaseUrl()),
  );
  const [isInitialLoading, setIsInitialLoading] = useState<boolean>(
    autoStart && !initialSnapshot,
  );
  const [isRefreshing, setIsRefreshing] = useState<boolean>(false);
  const [pollingEnabled, setPollingEnabled] = useState<boolean>(autoStart);
  const [nowMs, setNowMs] = useState<number | null>(null);

  const activeAbortRef = useRef<AbortController | null>(null);
  const mountedRef = useRef<boolean>(true);
  const lastSuccessRef = useRef<string | null>(
    initialSnapshot?.lastSuccessfulApiUpdateUtc ?? null,
  );

  const runFetch = useCallback(async () => {
    activeAbortRef.current?.abort();
    const controller = new AbortController();
    activeAbortRef.current = controller;

    setIsRefreshing(true);
    try {
      const next = await fetchDashboardSnapshot({
        signal: controller.signal,
        previousLastSuccessfulApiUpdateUtc: lastSuccessRef.current,
      });
      if (!mountedRef.current || controller.signal.aborted) {
        return;
      }
      if (next.lastSuccessfulApiUpdateUtc) {
        lastSuccessRef.current = next.lastSuccessfulApiUpdateUtc;
      }
      setSnapshot(next);
      setIsInitialLoading(false);
    } finally {
      if (mountedRef.current && activeAbortRef.current === controller) {
        setIsRefreshing(false);
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    return () => {
      mountedRef.current = false;
      activeAbortRef.current?.abort();
    };
  }, []);

  // Client-only 1-second UTC clock (deferred until mount to keep SSR hydration deterministic).
  useEffect(() => {
    const startTimer = window.setTimeout(() => {
      setNowMs(Date.now());
    }, 0);
    const interval = window.setInterval(() => {
      setNowMs(Date.now());
    }, 1000);
    return () => {
      window.clearTimeout(startTimer);
      window.clearInterval(interval);
    };
  }, []);

  // Initial fetch on mount.
  useEffect(() => {
    if (!autoStart) {
      return;
    }
    const timer = window.setTimeout(() => {
      void runFetch();
    }, 0);
    return () => {
      window.clearTimeout(timer);
    };
  }, [autoStart, runFetch]);

  // Safe visibility-aware polling interval.
  useEffect(() => {
    if (!pollingEnabled) {
      return;
    }
    const tick = () => {
      if (typeof document !== "undefined" && document.visibilityState === "hidden") {
        return;
      }
      void runFetch();
    };
    const interval = window.setInterval(tick, pollIntervalMs);
    const onVisibility = () => {
      if (document.visibilityState === "visible") {
        void runFetch();
      }
    };
    document.addEventListener("visibilitychange", onVisibility);
    return () => {
      window.clearInterval(interval);
      document.removeEventListener("visibilitychange", onVisibility);
    };
  }, [pollingEnabled, pollIntervalMs, runFetch]);

  const togglePolling = useCallback(() => {
    setPollingEnabled((prev) => !prev);
  }, []);

  const apiState = useMemo(() => classifyApiConnectivity(snapshot), [snapshot]);
  const platformAssessment = useMemo(
    () => classifyOverallPlatformStatus(snapshot),
    [snapshot],
  );
  const staleness = useMemo(
    () =>
      nowMs === null
        ? { isStale: false, ageMs: null }
        : getStalenessInfo(snapshot.lastSuccessfulApiUpdateUtc, nowMs, staleThresholdMs),
    [nowMs, snapshot.lastSuccessfulApiUpdateUtc, staleThresholdMs],
  );

  const value = useMemo<TelemetryContextValue>(
    () => ({
      snapshot,
      apiState,
      platformAssessment,
      isInitialLoading,
      isRefreshing,
      pollingEnabled,
      pollIntervalMs,
      isStale: staleness.isStale,
      staleAgeMs: staleness.ageMs,
      nowMs,
      refreshNow: runFetch,
      togglePolling,
    }),
    [
      snapshot,
      apiState,
      platformAssessment,
      isInitialLoading,
      isRefreshing,
      pollingEnabled,
      pollIntervalMs,
      staleness.isStale,
      staleness.ageMs,
      nowMs,
      runFetch,
      togglePolling,
    ],
  );

  return <TelemetryContext.Provider value={value}>{children}</TelemetryContext.Provider>;
}

export function useTelemetry(): TelemetryContextValue {
  const ctx = useContext(TelemetryContext);
  if (!ctx) {
    throw new Error("useTelemetry must be used inside a TelemetryProvider");
  }
  return ctx;
}
