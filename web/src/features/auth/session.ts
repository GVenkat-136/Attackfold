import type { MeResponse } from "../../types/api.ts";
import { LOGOUT_PATH, ME_PATH } from "./authPaths.ts";

export type Session =
  | { status: "signedIn"; me: MeResponse }
  | { status: "signedOut" }
  | { status: "unreachable" };

export async function loadSession(): Promise<Session> {
  try {
    const response = await fetch(ME_PATH, { signal: AbortSignal.timeout(5000) });
    if (response.status === 401) return { status: "signedOut" };
    if (!response.ok) return { status: "unreachable" };
    return { status: "signedIn", me: (await response.json()) as MeResponse };
  } catch {
    return { status: "unreachable" };
  }
}

export type SignOutResult = "done" | "sessionEnded" | "failed";

export async function signOut(path: string): Promise<SignOutResult> {
  try {
    const response = await fetch(path, { method: "POST" });
    if (response.ok) return "done";
    if (response.status !== 401) return "failed";
    // This browser is already signed out. Other devices are not, so
    // "everywhere" must not be reported as done.
    return path === LOGOUT_PATH ? "done" : "sessionEnded";
  } catch {
    return "failed";
  }
}
