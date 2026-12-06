const rawApi = (process.env.NEXT_PUBLIC_API_URL || "").trim();

export const API_BASE = rawApi
  ? rawApi.startsWith("http://") || rawApi.startsWith("https://")
    ? rawApi.replace(/\/+$/, "")
    : `https://${rawApi.replace(/\/+$/, "")}`
  : typeof window !== "undefined" &&
    window.location.hostname !== "localhost" &&
    window.location.hostname !== "127.0.0.1"
  ? "/backend"
  : "http://127.0.0.1:8000";

export async function apiFetch<T>(path: string, options: RequestInit = {}, token?: string | null): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string> | undefined),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { ...options, headers });
  if (!res.ok) {
    const err = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(err.detail || `Request failed (${res.status})`);
  }
  return res.json();
}
