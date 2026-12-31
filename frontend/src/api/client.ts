import { useState, useEffect } from "react";
export interface Account {
  username: string;
  display_name: string;
  increment: number;
}
export async function request<T>(
  path: string,
  method = "GET",
  data?: unknown,
): Promise<T> {
  const res = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json", "X-IronIQ": "1" },
    body: JSON.stringify(data),
  });
  if (res.status === 204) return undefined as T;
  const json = await res.json().catch(() => null);
  if (!res.ok) {
    if (res.status === 401 && path !== "auth/login")
      window.dispatchEvent(new Event("signedout"));
    const detail = json?.detail;
    throw new Error(
      Array.isArray(detail)
        ? detail[0].msg
        : detail || "Could not reach IronIQ. Check that the server is running.",
    );
  }
  if (json === null) throw new Error("Unexpected server response. Check history before retrying.");
  return json;
}
export function useLoad<T>(load: () => Promise<T>) {
  const [data, setData] = useState<T>();
  const [error, setError] = useState("");
  useEffect(() => {
    let active = true;
    load()
      .then((value) => {
        if (active) setData(value);
      })
      .catch((e) => {
        if (active) setError(e.message);
      });
    return () => {
      active = false;
    };
  }, [load]);
  return { data, error, setData };
}
