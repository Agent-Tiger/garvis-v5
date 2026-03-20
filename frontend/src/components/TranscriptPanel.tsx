"use client";

import { useEffect, useRef } from "react";
import type { TranscriptEntry } from "@/types";

interface TranscriptPanelProps {
  transcript: TranscriptEntry[];
}

export function TranscriptPanel({ transcript }: TranscriptPanelProps) {
  const bottomRef = useRef<HTMLDivElement | null>(null);

  // Auto-scroll to bottom whenever new entries arrive
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [transcript]);

  if (transcript.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center overflow-y-auto">
        <p className="text-zinc-700 text-sm select-none">
          Your conversation will appear here
        </p>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto px-4 py-4 space-y-3 scrollbar-thin scrollbar-thumb-zinc-800">
      {transcript.map((entry) => (
        <MessageBubble key={entry.id} entry={entry} />
      ))}
      <div ref={bottomRef} />
    </div>
  );
}

interface MessageBubbleProps {
  entry: TranscriptEntry;
}

function MessageBubble({ entry }: MessageBubbleProps) {
  const isUser = entry.role === "user";

  const timeString = entry.timestamp.toLocaleTimeString([], {
    hour: "2-digit",
    minute: "2-digit",
  });

  return (
    <div
      className={`flex flex-col gap-1 ${isUser ? "items-end" : "items-start"}`}
    >
      <div
        className={[
          "max-w-[75%] px-4 py-2.5 rounded-2xl text-sm leading-relaxed",
          isUser
            ? "bg-zinc-700 text-zinc-100 rounded-br-sm"
            : "bg-zinc-800 text-zinc-200 rounded-bl-sm",
        ].join(" ")}
      >
        {entry.text}
      </div>
      <span className="text-xs text-zinc-600 px-1 select-none">
        {timeString}
      </span>
    </div>
  );
}
