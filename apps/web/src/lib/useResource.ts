"use client";

import { useCallback, useEffect, useState } from "react";
import { toApiError, type ApiError } from "./api/errors.ts";

interface State<T> {
  key: string;
  data: T | null;
  error: ApiError | null;
  loader: unknown;
  tick: number;
}

/**
 * Loads data for a screen. `loader` must be memoised. Data already shown for the
 * same `key` stays visible while it is refreshed.
 */
export function useResource<T>(key: string, loader: (signal: AbortSignal) => Promise<T>) {
  const [tick, setTick] = useState(0);
  const [state, setState] = useState<State<T> | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    loader(controller.signal).then(
      (data) => {
        if (!controller.signal.aborted) setState({ key, data, error: null, loader, tick });
      },
      (error: unknown) => {
        if (controller.signal.aborted) return;
        setState((previous) => ({
          key,
          data: previous?.key === key ? previous.data : null,
          error: toApiError(error),
          loader,
          tick,
        }));
      },
    );
    return () => controller.abort();
  }, [key, loader, tick]);

  const current = state?.key === key ? state : null;
  const pending = !current || current.loader !== loader || current.tick !== tick;
  const reload = useCallback(() => setTick((value) => value + 1), []);

  return {
    data: current?.data ?? null,
    error: pending ? null : current.error,
    pending,
    reload,
  };
}
