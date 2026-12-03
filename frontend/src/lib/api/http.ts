import { authFetch } from "../session";

/** Message of a caught value, for surfacing in the UI. */
export function messageOf(err: unknown, fallback: string): string {
  return err instanceof Error && err.message ? err.message : fallback;
}

/** Human-readable message from a FastAPI error body (`detail` as string or validation list). */
export async function errorDetail(res: Response, fallback: string): Promise<string> {
  const body = await res.json().catch(() => null);
  const detail = body?.detail;
  if (typeof detail === "string" && detail) return detail;
  if (Array.isArray(detail)) {
    const msg = detail
      .map((d: { msg?: string }) => d.msg)
      .filter(Boolean)
      .join("; ");
    if (msg) return msg;
  }
  return fallback;
}

/** authFetch that turns a non-2xx response into an Error carrying the server's message. */
export async function request(path: string, fallback: string, init?: RequestInit): Promise<Response> {
  const res = await authFetch(path, init);
  if (!res.ok) throw new Error(await errorDetail(res, fallback));
  return res;
}

export async function requestJson<T>(path: string, fallback: string, init?: RequestInit): Promise<T> {
  return (await request(path, fallback, init)).json();
}

export async function requestBlob(path: string, fallback: string, init?: RequestInit): Promise<Blob> {
  return (await request(path, fallback, init)).blob();
}

export async function requestVoid(path: string, fallback: string, init?: RequestInit): Promise<void> {
  await request(path, fallback, init);
}

export function jsonInit(method: string, body: unknown): RequestInit {
  return {
    method,
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  };
}
