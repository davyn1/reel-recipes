import { useCallback, useEffect, useState, type DependencyList } from "react";

import { ApiError } from "./api";

export type Load<T> =
  | { state: "loading"; data?: undefined; error?: undefined }
  | { state: "ready"; data: T; error?: undefined }
  | { state: "error"; data?: undefined; error: ApiError };

/** Run `load` whenever `deps` change, cancelling the previous request so a slow answer to an
 * old search can't overwrite a newer one. */
export function useLoad<T>(load: (signal: AbortSignal) => Promise<T>, deps: DependencyList) {
  const [result, setResult] = useState<Load<T>>({ state: "loading" });
  const [attempt, setAttempt] = useState(0);
  const run = useCallback(load, deps);

  useEffect(() => {
    const controller = new AbortController();
    setResult((r) => (r.state === "ready" ? r : { state: "loading" })); // keep old results while reloading
    run(controller.signal).then(
      (data) => setResult({ state: "ready", data }),
      (error) => {
        if (controller.signal.aborted) return;
        setResult({ state: "error", error: error instanceof ApiError ? error : new ApiError(String(error), null) });
      },
    );
    return () => controller.abort();
  }, [run, attempt]);

  return { ...result, reload: () => setAttempt((n) => n + 1) };
}
