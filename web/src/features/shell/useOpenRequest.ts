import { useEffect } from "react";
import { useLocation } from "react-router";

export type OpenRequest = "scope" | "asset";

/** Opens a form when a quick action asked for it. */
export function useOpenRequest(form: OpenRequest, open: () => void): void {
  const { key, state } = useLocation();
  const wanted = (state as { open?: string } | null)?.open === form;
  useEffect(() => {
    if (wanted) open();
    // Once for each navigation, not each time the callback is recreated.
  }, [key, wanted]);
}
