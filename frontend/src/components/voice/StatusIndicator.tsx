"use client";

import type { PipelineState } from "@/types";

interface StatusIndicatorProps {
  state: PipelineState;
}

export function StatusIndicator({ state }: StatusIndicatorProps) {
  if (state === "idle") {
    return (
      <p className="text-sm text-zinc-500 select-none tracking-wide">
        Hold <kbd className="px-1.5 py-0.5 rounded bg-zinc-800 text-zinc-300 text-xs font-mono border border-zinc-700">space</kbd> to speak
      </p>
    );
  }

  if (state === "listening") {
    return (
      <div className="flex items-center gap-2">
        {/* Pulsing red dot */}
        <span className="relative flex h-2.5 w-2.5">
          <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-500 opacity-75" />
          <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-red-500" />
        </span>
        <span className="text-sm text-zinc-400 tracking-wide select-none">
          Listening...
        </span>
      </div>
    );
  }

  if (state === "thinking") {
    return (
      <div className="flex items-center gap-2">
        <span className="text-sm text-zinc-400 tracking-wide select-none">
          Thinking
        </span>
        <ThinkingDots />
      </div>
    );
  }

  if (state === "speaking") {
    return (
      <p className="text-sm text-zinc-400 tracking-wide select-none">
        Speaking
      </p>
    );
  }

  return null;
}

function ThinkingDots() {
  return (
    <span className="flex items-center gap-0.5" aria-label="thinking">
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          className="inline-block w-1 h-1 rounded-full bg-zinc-400"
          style={{
            animation: `dot-bounce 1.2s ease-in-out ${i * 0.2}s infinite`,
          }}
        />
      ))}
    </span>
  );
}
