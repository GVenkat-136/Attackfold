export type SignInError = { title: string; description: string };

const UNVERIFIED_EMAIL: SignInError = {
  title: "Your Google email is not verified",
  description: "Verify it with Google, or use another Google account.",
};

const PROVIDER_FAILED: SignInError = {
  title: "Google sign-in did not finish",
  description: "Try again, or use another Google account.",
};

/**
 * Reads the error code the backend adds when it sends a person back.
 * The value itself is never shown, because anyone can edit a URL.
 */
export function readSignInError(search: string): SignInError | null {
  const code = new URLSearchParams(search).get("auth_error");
  if (code === null) return null;
  return code === "unverified_email" ? UNVERIFIED_EMAIL : PROVIDER_FAILED;
}
