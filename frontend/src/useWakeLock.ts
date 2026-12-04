import { useEffect, useState } from "react";

/** Keep the screen on while mounted, where the browser allows it (Screen Wake Lock API).
 * The lock drops when the tab is hidden, so it's taken again on return. Returns whether it's held. */
export function useWakeLock(): boolean {
  const [held, setHeld] = useState(false);

  useEffect(() => {
    const wakeLock = (navigator as Navigator & { wakeLock?: { request(type: "screen"): Promise<WakeLockSentinel> } })
      .wakeLock;
    if (!wakeLock) return;
    let sentinel: WakeLockSentinel | null = null;
    let cancelled = false;

    const take = () => {
      if (document.visibilityState !== "visible") return;
      wakeLock.request("screen").then(
        (s) => {
          if (cancelled) {
            void s.release();
            return;
          }
          sentinel = s;
          setHeld(true);
          s.addEventListener("release", () => setHeld(false));
        },
        () => setHeld(false), // refused (battery saver, permissions): cooking still works
      );
    };

    take();
    document.addEventListener("visibilitychange", take);
    return () => {
      cancelled = true;
      document.removeEventListener("visibilitychange", take);
      void sentinel?.release();
    };
  }, []);

  return held;
}

interface WakeLockSentinel extends EventTarget {
  release(): Promise<void>;
}
