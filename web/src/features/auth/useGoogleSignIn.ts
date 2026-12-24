import { useEffect, useState } from "react";

import { GOOGLE_LOGIN_PATH } from "./authPaths";

export function useGoogleSignIn() {
  const [isLoading, setLoading] = useState(false);

  // Coming back with the browser's Back button must not leave a spinner.
  useEffect(() => {
    const reset = () => setLoading(false);
    window.addEventListener("pageshow", reset);
    return () => window.removeEventListener("pageshow", reset);
  }, []);

  function signIn() {
    setLoading(true);
    window.location.assign(GOOGLE_LOGIN_PATH);
  }

  return { isLoading, signIn };
}
