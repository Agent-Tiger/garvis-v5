"use client";

import { useEffect, useRef } from "react";
import type { TranscriptEntry } from "@/types";

interface TranscriptPanelProps {
  transcript: TranscriptEntry[];
}

export function TranscriptPanel({ transcript }: TranscriptPanelProps) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [transcript]);

  if (transcript.length === 0) {
    return (
      <div
        className="flex-1 flex items-center justify-center"
        style={{ color: "var(--text3)", fontFamily: "'Space Mono', monospace", fontSize: "0.65rem", letterSpacing: "0.1em" }}
      >
        NO ENTRIES
      </div>
    );
  }

  return (
    <div
      className="flex-1 overflow-y-auto scrollbar-thin"
      style={{ padding: "1.5rem 1.5rem 2rem" }}
    >
      <div style={{ display: "flex", flexDirection: "column", gap: "1.25rem" }}>
        {transcript.map((entry) => (
          <MessageRow key={entry.id} entry={entry} />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}

function MessageRow({ entry }: { entry: TranscriptEntry }) {
  const isUser = entry.role === "user";
  const time   = entry.timestamp.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });

  return (
    <div
      className="animate-fade-in"
      style={{
        display: "flex",
        flexDirection: "column",
        alignItems: isUser ? "flex-end" : "flex-start",
        gap: "0.25rem",
      }}
    >
      {/* Role label */}
      <span
        style={{
          fontFamily: "'Space Mono', monospace",
          fontSize: "0.55rem",
          letterSpacing: "0.14em",
          textTransform: "uppercase",
          color: isUser ? "var(--text3)" : "var(--gold-dim)",
        }}
      >
        {isUser ? "YOU" : "GARVIS"} · {time}
      </span>

      {/* Message bubble */}
      <div
        style={{
          maxWidth: "78%",
          padding: "0.75rem 1rem",
          background: isUser ? "var(--surface2)" : "var(--surface)",
          border: `1px solid ${isUser ? "var(--border2)" : "var(--border)"}`,
          borderRadius: "var(--radius)",
          color: isUser ? "var(--text)" : "var(--text)",
          fontFamily: "'Inter', sans-serif",
          fontSize: "0.85rem",
          lineHeight: 1.6,
          letterSpacing: "0.01em",
        }}
      >
        {entry.text}
      </div>
    </div>
  );
}
