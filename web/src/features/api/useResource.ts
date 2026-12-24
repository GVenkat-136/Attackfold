import { useCallback, useEffect, useState } from "react";

import { request, type Result } from "./client";

/** Loads one resource. A null result means it is still loading. */
export function useResource<T>(path: string | null) {
  const [state, setState] = useState<{ path: string; result: Result<T> } | null>(null);

  const reload = useCallback(async () => {
    if (!path) return;
    const result = await request<T>(path);
    // The session ended: go to the sign-in page.
    if (!result.ok && result.status === 401) window.location.assign("/");
    else setState({ path, result });
  }, [path]);

  useEffect(() => {
    void reload();
  }, [reload]);

  // Never show another page's data while the new one loads.
  return { result: state?.path === path ? state.result : null, reload };
}
