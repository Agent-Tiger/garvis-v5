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

interface CalendarAuthState {
  calendarConnected: boolean;
  loading: boolean;
  error: string | null;
  connectCalendar: () => Promise<void>;
  disconnectCalendar: () => Promise<void>;
}

export function useCalendarAuth(): CalendarAuthState {
  const [calendarConnected, setCalendarConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await fetch(`${BACKEND_URL}/api/calendar/status`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          const data = await res.json();
          setCalendarConnected(data.connected ?? false);
        }
      } catch {
        // silent — Calendar just shows as not connected
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, [userId]);

  const connectCalendar = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/calendar/auth`, {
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
      console.error("connectCalendar:", err);
    }
  }, [userId]);

  const disconnectCalendar = useCallback(async () => {
    setError(null);
    try {
      await fetch(`${BACKEND_URL}/api/calendar/disconnect`, {
        method: "DELETE",
        headers: { "x-user-id": userId },
      });
      setCalendarConnected(false);
    } catch (err) {
      setError("Disconnect failed. Try again.");
      console.error("disconnectCalendar:", err);
    }
  }, [userId]);

  return { calendarConnected, loading, error, connectCalendar, disconnectCalendar };
}
