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

interface SlackAuthState {
  slackConnected: boolean;
  loading: boolean;
  error: string | null;
  connectSlack: () => Promise<void>;
  disconnectSlack: () => Promise<void>;
}

export function useSlackAuth(): SlackAuthState {
  const [slackConnected, setSlackConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await fetch(`${BACKEND_URL}/api/slack/status`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          const data = await res.json();
          setSlackConnected(data.connected ?? false);
        }
      } catch {
        // silent — Slack just shows as not connected
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, [userId]);

  const connectSlack = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/slack/auth`, {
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
      console.error("connectSlack:", err);
    }
  }, [userId]);

  const disconnectSlack = useCallback(async () => {
    setError(null);
    try {
      await fetch(`${BACKEND_URL}/api/slack/disconnect`, {
        method: "DELETE",
        headers: { "x-user-id": userId },
      });
      setSlackConnected(false);
    } catch (err) {
      setError("Disconnect failed. Try again.");
      console.error("disconnectSlack:", err);
    }
  }, [userId]);

  return { slackConnected, loading, error, connectSlack, disconnectSlack };
}
