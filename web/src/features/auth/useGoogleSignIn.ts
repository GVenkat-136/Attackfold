import { useEffect, useState } from "react";

import { GOOGLE_LOGIN_PATH } from "./authPaths";

export type SignInStatus = "idle" | "loading" | "unavailable";

/** In development, asks through the Vite proxy whether the route redirects. */
async function routeIsReady(): Promise<boolean> {
  try {
    const response = await fetch(GOOGLE_LOGIN_PATH, {
      redirect: "manual",
      signal: AbortSignal.timeout(5000),
    });
    return response.type === "opaqueredirect";
  } catch {
    return false;
  }
}

export function useGoogleSignIn() {
  const [status, setStatus] = useState<SignInStatus>("idle");

  // Coming back with the browser's Back button must not leave a spinner.
  useEffect(() => {
    const reset = () => setStatus("idle");
    window.addEventListener("pageshow", reset);
    return () => window.removeEventListener("pageshow", reset);
  }, []);

  async function signIn() {
    setStatus("loading");
    if (import.meta.env.DEV && !(await routeIsReady())) {
      setStatus("unavailable");
      return;
    }
    const apiUrl = import.meta.env.VITE_API_URL ?? "";
    window.location.assign(`${apiUrl}${GOOGLE_LOGIN_PATH}`);
  }

  return { status, signIn };
}
