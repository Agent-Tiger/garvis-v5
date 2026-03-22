"use client";

import { useCallback, useEffect, useState } from "react";
import { BACKEND_URL, getUserId } from "@/lib/utils";

export type OAuthProvider = "gmail" | "calendar" | "notion" | "slack";

export interface OAuthProviderState {
  connected: boolean;
  loading: boolean;
  error: string | null;
  connect: () => Promise<void>;
  disconnect: () => Promise<void>;
}

export function useOAuthProvider(provider: OAuthProvider): OAuthProviderState {
  const [connected, setConnected] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  useEffect(() => {
    async function checkStatus() {
      try {
        const res = await fetch(`${BACKEND_URL}/api/${provider}/status`, {
          headers: { "x-user-id": userId },
        });
        if (res.ok) {
          const data = await res.json();
          setConnected(data.connected ?? false);
        }
      } catch {
        // silent — shows as not connected
      } finally {
        setLoading(false);
      }
    }
    checkStatus();
  }, [provider, userId]);

  const connect = useCallback(async () => {
    setError(null);
    try {
      const res = await fetch(`${BACKEND_URL}/api/${provider}/auth`, {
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
      console.error(`connect ${provider}:`, err);
    }
  }, [provider, userId]);

  const disconnect = useCallback(async () => {
    setError(null);
    try {
      await fetch(`${BACKEND_URL}/api/${provider}/disconnect`, {
        method: "DELETE",
        headers: { "x-user-id": userId },
      });
      setConnected(false);
    } catch (err) {
      setError("Disconnect failed. Try again.");
      console.error(`disconnect ${provider}:`, err);
    }
  }, [provider, userId]);

  return { connected, loading, error, connect, disconnect };
}
