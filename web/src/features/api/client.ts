export type Result<T> =
  | { ok: true; data: T }
  | { ok: false; status: number; message: string };

const UNREACHABLE = "We cannot reach the server. Check your connection and try again.";
const INVALID_INPUT = "Check what you entered. A name can be up to 100 characters.";

/** Calls our own API. Errors come back as plain sentences that are safe to show. */
export async function request<T>(
  path: string,
  method: "GET" | "POST" | "PATCH" | "PUT" | "DELETE" = "GET",
  body?: unknown,
): Promise<Result<T>> {
  try {
    const response = await fetch(path, {
      method,
      headers: body === undefined ? undefined : { "content-type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: AbortSignal.timeout(10000),
    });
    if (response.ok) {
      const data = response.status === 204 ? undefined : await response.json();
      return { ok: true, data: data as T };
    }
    return { ok: false, status: response.status, message: await readMessage(response) };
  } catch {
    return { ok: false, status: 0, message: UNREACHABLE };
  }
}

async function readMessage(response: Response): Promise<string> {
  if (response.status === 422) return INVALID_INPUT;
  if (response.status >= 500) return UNREACHABLE;
  try {
    const { detail } = (await response.json()) as { detail?: unknown };
    if (typeof detail === "string") return detail;
  } catch {
    // Not JSON: fall through to the general sentence.
  }
  return "Something went wrong. Try again.";
}
