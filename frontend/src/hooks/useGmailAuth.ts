"use client";

import { useCallback, useEffect, useState } from "react";

const BACKEND_URL = process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

/** Must match the getUserId() in useVoiceSession — same localStorage key. */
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

interface GmailAuthState {
  gmailConnected: boolean;
  loading: boolean;
  error: string | null;
  connectGmail: () => Promise<void>;
  disconnectGmail: () => Promise<void>;
}

export function useGmailAuth(): GmailAuthState {
  const [gmailConnected, setGmailConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await fetch(`${BACKEND_URL}/api/gmail/status`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          const data = await res.json();
          setGmailConnected(data.connected ?? false);
        }
      } catch {
        // silent — Gmail just shows as not connected
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, [userId]);

  const connectGmail = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/gmail/auth`, {
        headers: { "x-user-id": userId },
      });
      if (!res.ok) {
        let message = `Backend error ${res.status}`;
        try {
          const body = await res.json();
          message = body.detail ?? message;
        } catch { /* ignore parse error */ }
        setError(message);
        return;
      }
      const { auth_url } = await res.json();
      window.location.href = auth_url;
    } catch (err) {
      setError("Could not reach the backend. Is it running?");
      console.error("connectGmail:", err);
    }
  }, [userId]);

  const disconnectGmail = useCallback(async () => {
    setError(null);
    try {
      await fetch(`${BACKEND_URL}/api/gmail/disconnect`, {
        method: "DELETE",
        headers: { "x-user-id": userId },
      });
      setGmailConnected(false);
    } catch (err) {
      setError("Disconnect failed. Try again.");
      console.error("disconnectGmail:", err);
    }
  }, [userId]);

  return { gmailConnected, loading, error, connectGmail, disconnectGmail };
}
