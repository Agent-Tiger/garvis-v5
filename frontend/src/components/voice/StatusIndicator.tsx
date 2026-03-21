"use client";

import type { PipelineState } from "@/types";

interface StatusIndicatorProps {
  state: PipelineState;
  handsFreeEnabled?: boolean;
}

const LABEL: Record<string, string> = {
  idle:      "STANDBY",
  listening: "LISTENING",
  thinking:  "PROCESSING",
  speaking:  "RESPONDING",
};

export function StatusIndicator({ state, handsFreeEnabled }: StatusIndicatorProps) {
  const dotColor = () => {
    if (state === "listening") return "#e74c3c";
    if (state === "speaking")  return "var(--gold)";
    if (state === "thinking")  return "#5b8dd9";
    if (handsFreeEnabled)      return "rgba(52,211,153,0.9)";
    return "var(--text3)";
  };

  const labelColor = () => {
    if (state === "listening") return "#e74c3c";
    if (state === "speaking")  return "var(--gold)";
    if (state === "thinking")  return "#7baae8";
    if (handsFreeEnabled)      return "rgba(52,211,153,0.9)";
    return "var(--text3)";
  };

  const label = state === "idle" && handsFreeEnabled ? "ACTIVE" : LABEL[state] ?? "STANDBY";
  const animated = state !== "idle" || handsFreeEnabled;

  return (
    <div
      style={{
        display: "flex",
        alignItems: "center",
        gap: "0.5rem",
        height: "20px",
      }}
    >
      {/* Status dot */}
      <span
        style={{
          position: "relative",
          display: "inline-flex",
          width: "6px",
          height: "6px",
          flexShrink: 0,
        }}
      >
        {animated && (
          <span
            style={{
              position: "absolute",
              inset: 0,
              borderRadius: "50%",
              background: dotColor(),
              opacity: 0.5,
              animation: "pulse-ring 1.6s ease-out infinite",
            }}
          />
        )}
        <span
          style={{
            position: "relative",
            display: "inline-flex",
            width: "6px",
            height: "6px",
            borderRadius: "50%",
            background: dotColor(),
          }}
        />
      </span>

      {/* Label */}
      <span
        style={{
          fontFamily: "'Space Mono', monospace",
          fontSize: "0.62rem",
          letterSpacing: "0.15em",
          textTransform: "uppercase",
          color: labelColor(),
          userSelect: "none",
        }}
      >
        {label}
        {state === "thinking" && <ThinkingDots />}
      </span>
    </div>
  );
}

function ThinkingDots() {
  return (
    <span style={{ display: "inline-flex", alignItems: "center", gap: "2px", marginLeft: "4px" }}>
      {[0, 1, 2].map((i) => (
        <span
          key={i}
          style={{
            display: "inline-block",
            width: "3px",
            height: "3px",
            borderRadius: "50%",
            background: "#7baae8",
            animation: `dot-bounce 1.2s ease-in-out ${i * 0.2}s infinite`,
          }}
        />
      ))}
    </span>
  );
}
