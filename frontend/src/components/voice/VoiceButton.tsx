"use client";

import { useEffect } from "react";
import type { PipelineState } from "@/types";

interface VoiceButtonProps {
  isRecording: boolean;
  pipelineState: PipelineState;
  handsFreeEnabled: boolean;
  onStart: () => void;
  onStop: () => void;
  onToggleHandsFree: () => void;
}

export function VoiceButton({
  isRecording,
  pipelineState,
  handsFreeEnabled,
  onStart,
  onStop,
  onToggleHandsFree,
}: VoiceButtonProps) {
  const isSpeaking = pipelineState === "speaking";

  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code !== "Space" || e.repeat) return;
      e.preventDefault();
      if (handsFreeEnabled) {
        if (isSpeaking) onStart();
      } else {
        isRecording ? onStop() : onStart();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onStart, onStop, isRecording, isSpeaking, handsFreeEnabled]);

  const handleMainClick = () => {
    if (handsFreeEnabled) {
      if (isSpeaking) onStart();
      else if (isRecording) onStop();
    } else {
      isRecording ? onStop() : onStart();
    }
  };

  // Button appearance
  const btnStyle = (): React.CSSProperties => {
    if (isRecording) {
      return {
        background: "transparent",
        border: "1px solid #c0392b",
        boxShadow: "0 0 0 0 rgba(192,57,43,0.4)",
        animation: "gold-pulse 1.4s ease-out infinite",
      };
    }
    if (isSpeaking) {
      return {
        background: "transparent",
        border: "1px solid var(--gold)",
        boxShadow: "0 0 24px rgba(181,159,74,0.15)",
        animation: "gold-pulse 1.2s ease-out infinite",
      };
    }
    if (handsFreeEnabled) {
      return {
        background: "transparent",
        border: "1px solid rgba(52,211,153,0.5)",
      };
    }
    return {
      background: "transparent",
      border: "1px solid var(--border2)",
    };
  };

  const iconColor = () => {
    if (isRecording) return "#e74c3c";
    if (isSpeaking)  return "var(--gold)";
    if (handsFreeEnabled) return "rgba(52,211,153,0.9)";
    return "var(--text2)";
  };

  return (
    <div className="flex flex-col items-center gap-3">
      {/* Hands-free toggle */}
      <button
        type="button"
        onClick={onToggleHandsFree}
        aria-pressed={handsFreeEnabled}
        style={{
          display: "flex",
          alignItems: "center",
          gap: "0.5rem",
          padding: "0.375rem 0.875rem",
          background: "transparent",
          border: handsFreeEnabled
            ? "1px solid rgba(52,211,153,0.4)"
            : "1px solid var(--border2)",
          borderRadius: "var(--radius)",
          fontFamily: "'Space Mono', monospace",
          fontSize: "0.6rem",
          letterSpacing: "0.12em",
          textTransform: "uppercase" as const,
          color: handsFreeEnabled ? "rgba(52,211,153,0.9)" : "var(--text3)",
          cursor: "pointer",
          transition: "all 0.15s",
        }}
      >
        <span
          style={{
            display: "inline-block",
            width: "6px",
            height: "6px",
            borderRadius: "50%",
            background: handsFreeEnabled ? "rgba(52,211,153,0.9)" : "var(--text3)",
            flexShrink: 0,
            transition: "background 0.15s",
          }}
        />
        Hands-free
      </button>

      {/* Main button */}
      <div className="relative flex items-center justify-center">
        {/* Pulse ring when recording */}
        {isRecording && (
          <span
            className="absolute rounded-full"
            style={{
              width: "72px",
              height: "72px",
              border: "1px solid rgba(192,57,43,0.4)",
              animation: "pulse-ring 1.4s ease-out infinite",
            }}
          />
        )}
        {isSpeaking && (
          <span
            className="absolute rounded-full"
            style={{
              width: "72px",
              height: "72px",
              border: "1px solid rgba(181,159,74,0.3)",
              animation: "pulse-ring 1.2s ease-out infinite",
            }}
          />
        )}

        <button
          type="button"
          onClick={handleMainClick}
          onTouchStart={(e) => { e.preventDefault(); handleMainClick(); }}
          aria-label={
            isRecording     ? "Stop recording"
            : isSpeaking    ? "Interrupt Garvis"
            : handsFreeEnabled ? "Hands-free active"
            : "Start recording"
          }
          style={{
            position: "relative",
            zIndex: 10,
            display: "flex",
            alignItems: "center",
            justifyContent: "center",
            width: "64px",
            height: "64px",
            borderRadius: "50%",
            cursor: "pointer",
            outline: "none",
            transition: "box-shadow 0.2s, border-color 0.2s",
            ...btnStyle(),
          }}
        >
          {isRecording || isSpeaking ? (
            <StopIcon color={iconColor()} />
          ) : (
            <MicIcon color={iconColor()} />
          )}
        </button>
      </div>

      {/* Hint text */}
      <span
        style={{
          fontFamily: "'Space Mono', monospace",
          fontSize: "0.58rem",
          letterSpacing: "0.12em",
          textTransform: "uppercase",
          color: "var(--text3)",
          userSelect: "none",
        }}
      >
        {isSpeaking ? "tap to interrupt" : !handsFreeEnabled ? "space to speak" : "\u00a0"}
      </span>
    </div>
  );
}

function MicIcon({ color }: { color: string }) {
  return (
    <svg width="22" height="22" viewBox="0 0 24 24" fill="none"
      stroke={color} strokeWidth={1.5} strokeLinecap="round" strokeLinejoin="round"
      aria-hidden="true"
    >
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 10a7 7 0 0 0 14 0" />
      <line x1="12" y1="19" x2="12" y2="22" />
      <line x1="8"  y1="22" x2="16" y2="22" />
    </svg>
  );
}

function StopIcon({ color }: { color: string }) {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill={color} aria-hidden="true">
      <rect x="6" y="6" width="12" height="12" rx="2" />
    </svg>
  );
}
