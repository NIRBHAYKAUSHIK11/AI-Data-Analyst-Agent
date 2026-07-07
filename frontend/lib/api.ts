// Frontend API client. Centralizes auth, base URL, and SSE handling.

const BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") || "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  body: unknown;
  constructor(message: string, status: number, body: unknown) {
    super(message);
    this.status = status;
    this.body = body;
  }
}

function authHeaders(): HeadersInit {
  if (typeof window === "undefined") return {};
  const token = window.localStorage.getItem("access_token");
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new ApiError(body.detail || res.statusText, res.status, body);
  }
  return res.json() as Promise<T>;
}

export const api = {
  async get<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "GET",
      headers: { "Content-Type": "application/json", ...authHeaders(), ...(init?.headers || {}) },
      cache: "no-store",
      ...init,
    });
    return handle<T>(res);
  },
  async post<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", ...authHeaders(), ...(init?.headers || {}) },
      body: body ? JSON.stringify(body) : undefined,
      ...init,
    });
    return handle<T>(res);
  },
  async del<T>(path: string, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "DELETE",
      headers: { "Content-Type": "application/json", ...authHeaders(), ...(init?.headers || {}) },
      ...init,
    });
    return handle<T>(res);
  },
  async patch<T>(path: string, body?: unknown, init?: RequestInit): Promise<T> {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json", ...authHeaders(), ...(init?.headers || {}) },
      body: body ? JSON.stringify(body) : undefined,
      ...init,
    });
    return handle<T>(res);
  },

  /**
   * Stream a Server-Sent Events response and dispatch typed events to a callback.
   * Each event has the form:
   *   event: <name>\ndata: <json>\n\n
   */
  async stream(
    path: string,
    body: unknown,
    onEvent: (event: string, data: unknown) => void,
    signal?: AbortSignal,
  ): Promise<void> {
    const res = await fetch(`${BASE_URL}${path}`, {
      method: "POST",
      headers: { "Content-Type": "application/json", Accept: "text/event-stream", ...authHeaders() },
      body: JSON.stringify({ ...(body as Record<string, unknown>), stream: true }),
      signal,
    });
    if (!res.ok || !res.body) {
      const errBody = await res.json().catch(() => ({}));
      throw new ApiError(errBody.detail || res.statusText, res.status, errBody);
    }
    const reader = res.body.getReader();
    const decoder = new TextDecoder();
    let buf = "";
    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += decoder.decode(value, { stream: true });
      const frames = buf.split("\n\n");
      buf = frames.pop() ?? "";
      for (const frame of frames) {
        let event = "message";
        let data = "";
        for (const line of frame.split("\n")) {
          if (line.startsWith("event:")) event = line.slice(6).trim();
          else if (line.startsWith("data:")) data += line.slice(5).trim();
        }
        if (data) {
          try {
            onEvent(event, JSON.parse(data));
          } catch {
            onEvent(event, data);
          }
        }
      }
    }
  },
};

export const apiBase = BASE_URL;
