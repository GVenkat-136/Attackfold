import { useEffect } from "react";

/** Asks again every few seconds while a worker is busy. */
export function usePolling(isActive: boolean, reload: () => Promise<void>): void {
  useEffect(() => {
    if (!isActive) return;
    const timer = window.setInterval(() => void reload(), 2000);
    return () => window.clearInterval(timer);
  }, [isActive, reload]);
}
