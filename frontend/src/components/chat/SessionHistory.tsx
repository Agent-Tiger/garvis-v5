"use client";

import { useState, useEffect, useCallback } from "react";
import { BACKEND_URL, getUserId } from "@/lib/utils";

interface SessionItem {
  session_id: string;
  preview: string;
  timestamp: number;
}

function timeAgo(ts: number): string {
  const now = Date.now() / 1000;
  const diff = now - ts;
  if (diff < 60) return "Just now";
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`;
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`;
  return new Date(ts * 1000).toLocaleDateString();
}

export function SessionHistory({
  currentSessionId,
  onSelectSession,
  onNewSession,
  isOpen,
  onClose,
}: {
  currentSessionId: string;
  onSelectSession: (sessionId: string) => void;
  onNewSession: () => void;
  isOpen: boolean;
  onClose: () => void;
}) {
  const [sessions, setSessions] = useState<SessionItem[]>([]);

  const fetchSessions = useCallback(async () => {
    try {
      const userId = getUserId();
      const res = await fetch(
        `${BACKEND_URL}/api/session/list?user_id=${userId}&limit=20`
      );
      const data = await res.json();
      if (data.sessions) setSessions(data.sessions);
    } catch {
      // silent fail
    }
  }, []);

  useEffect(() => {
    if (isOpen) fetchSessions();
  }, [isOpen, fetchSessions]);

  return (
    <>
      {/* Backdrop */}
      {isOpen && (
        <div
          onClick={onClose}
          style={{
            position: "fixed",
            inset: 0,
            background: "rgba(0,0,0,0.5)",
            zIndex: 90,
          }}
        />
      )}

      {/* Panel */}
      <div
        style={{
          position: "fixed",
          top: 0,
          left: 0,
          bottom: 0,
          width: "280px",
          background: "var(--bg)",
          borderRight: "1px solid var(--border)",
          zIndex: 100,
          transform: isOpen ? "translateX(0)" : "translateX(-100%)",
          transition: "transform 0.2s ease",
          display: "flex",
          flexDirection: "column",
        }}
      >
        {/* Header */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            justifyContent: "space-between",
            padding: "1rem 1.25rem",
            borderBottom: "1px solid var(--border)",
          }}
        >
          <span
            style={{
              fontFamily: "'Space Mono', monospace",
              fontSize: "0.6rem",
              letterSpacing: "0.14em",
              textTransform: "uppercase",
              color: "var(--gold)",
            }}
          >
            History
          </span>
          <button
            onClick={onClose}
            style={{
              background: "none",
              border: "none",
              color: "var(--text3)",
              cursor: "pointer",
              fontSize: "1rem",
              padding: "0.25rem",
              lineHeight: 1,
            }}
          >
            x
          </button>
        </div>

        {/* New conversation button */}
        <button
          onClick={() => {
            onNewSession();
            onClose();
          }}
          style={{
            margin: "0.75rem 1rem",
            padding: "0.5rem 0.75rem",
            background: "var(--surface)",
            border: "1px solid var(--border)",
            borderRadius: "var(--radius)",
            color: "var(--text)",
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.6rem",
            letterSpacing: "0.1em",
            textTransform: "uppercase",
            cursor: "pointer",
            textAlign: "left",
            transition: "border-color 0.15s",
          }}
          onMouseEnter={(e) =>
            (e.currentTarget.style.borderColor = "var(--gold-dim)")
          }
          onMouseLeave={(e) =>
            (e.currentTarget.style.borderColor = "var(--border)")
          }
        >
          + New conversation
        </button>

        {/* Session list */}
        <div style={{ flex: 1, overflow: "auto", padding: "0 0.5rem" }}>
          {sessions.length === 0 ? (
            <p
              style={{
                textAlign: "center",
                color: "var(--text3)",
                fontSize: "0.7rem",
                marginTop: "2rem",
              }}
            >
              No past sessions
            </p>
          ) : (
            sessions.map((s) => {
              const isCurrent = s.session_id === currentSessionId;
              return (
                <button
                  key={s.session_id}
                  onClick={() => {
                    onSelectSession(s.session_id);
                    onClose();
                  }}
                  style={{
                    display: "block",
                    width: "100%",
                    textAlign: "left",
                    padding: "0.625rem 0.75rem",
                    margin: "0.125rem 0",
                    background: isCurrent ? "var(--surface)" : "transparent",
                    border: "none",
                    borderRadius: "var(--radius)",
                    cursor: "pointer",
                    transition: "background 0.15s",
                  }}
                  onMouseEnter={(e) => {
                    if (!isCurrent)
                      e.currentTarget.style.background = "var(--surface)";
                  }}
                  onMouseLeave={(e) => {
                    if (!isCurrent)
                      e.currentTarget.style.background = "transparent";
                  }}
                >
                  <div
                    style={{
                      fontSize: "0.75rem",
                      color: isCurrent ? "var(--gold)" : "var(--text)",
                      whiteSpace: "nowrap",
                      overflow: "hidden",
                      textOverflow: "ellipsis",
                      marginBottom: "0.2rem",
                    }}
                  >
                    {s.preview}
                  </div>
                  <div
                    style={{
                      fontFamily: "'Space Mono', monospace",
                      fontSize: "0.55rem",
                      color: "var(--text3)",
                      letterSpacing: "0.05em",
                    }}
                  >
                    {timeAgo(s.timestamp)}
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>
    </>
  );
}
