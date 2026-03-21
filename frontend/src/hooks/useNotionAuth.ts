"use client";

import { useCallback, useEffect, useState } from "react";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

function getUserId(): string {
  if (typeof window === "undefined") return "guest";
  const key = "garvis_user_id";
  let id = localStorage.getItem(key);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(key, id);
  }
  return id;
}

interface NotionAuthState {
  notionConnected: boolean;
  loading: boolean;
  error: string | null;
  connectNotion: () => Promise<void>;
  disconnectNotion: () => Promise<void>;
}

export function useNotionAuth(): NotionAuthState {
  const [notionConnected, setNotionConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await fetch(`${BACKEND_URL}/api/notion/status`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          const data = await res.json();
          setNotionConnected(data.connected ?? false);
        }
      } catch {
        // silent — Notion just shows as not connected
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, [userId]);

  const connectNotion = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/notion/auth`, {
        headers: { "x-user-id": userId },
      });
      if (!res.ok) {
        let message = `Backend error ${res.status}`;
        try {
          const body = await res.json();
          message = body.detail ?? message;
        } catch { /* ignore */ }
        setError(message);
        return;
      }
      const { auth_url } = await res.json();
      window.location.href = auth_url;
    } catch (err) {
      setError("Could not reach the backend. Is it running?");
      console.error("connectNotion:", err);
    }
  }, [userId]);

  const disconnectNotion = useCallback(async () => {
    setError(null);
    try {
      await fetch(`${BACKEND_URL}/api/notion/disconnect`, {
        method: "DELETE",
        headers: { "x-user-id": userId },
      });
      setNotionConnected(false);
    } catch (err) {
      setError("Disconnect failed. Try again.");
      console.error("disconnectNotion:", err);
    }
  }, [userId]);

  return { notionConnected, loading, error, connectNotion, disconnectNotion };
}
