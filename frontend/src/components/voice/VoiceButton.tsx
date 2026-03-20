"use client";

import { useEffect } from "react";
import type { PipelineState } from "@/types";

interface VoiceButtonProps {
  isRecording: boolean;
  pipelineState: PipelineState;
  onStart: () => void;
  onStop: () => void;
}

export function VoiceButton({
  isRecording,
  pipelineState,
  onStart,
  onStop,
}: VoiceButtonProps) {
  const isSpeaking = pipelineState === "speaking";

  // Spacebar toggles recording
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.code !== "Space") return;
      if (e.repeat) return;
      e.preventDefault();
      if (isRecording) {
        onStop();
      } else {
        onStart();
      }
    };

    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [onStart, onStop, isRecording]);

  return (
    <div className="flex flex-col items-center gap-3">
      {isSpeaking && (
        <p className="text-xs text-zinc-500 tracking-wide select-none animate-pulse">
          Tap to interrupt
        </p>
      )}

      {/* Button container with pulse ring */}
      <div className="relative flex items-center justify-center">
        {/* Animated ring when recording */}
        {isRecording && (
          <span
            className="absolute inline-flex rounded-full bg-red-500 opacity-30"
            style={{
              width: "80px",
              height: "80px",
              animation: "pulse-ring 1.4s ease-out infinite",
            }}
          />
        )}

        <button
          type="button"
          onClick={() => (isRecording ? onStop() : onStart())}
          onTouchStart={(e) => {
            e.preventDefault();
            isRecording ? onStop() : onStart();
          }}
          aria-label={
            isRecording
              ? "Stop recording"
              : isSpeaking
              ? "Interrupt Garvis"
              : "Start recording"
          }
          className={[
            "relative z-10 flex items-center justify-center rounded-full transition-all duration-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-white/30",
            "w-20 h-20 cursor-pointer select-none",
            isRecording
              ? "bg-red-500 hover:bg-red-600 shadow-lg shadow-red-500/30"
              : isSpeaking
              ? "bg-zinc-700 hover:bg-zinc-600 border border-zinc-600"
              : "bg-zinc-800 hover:bg-zinc-700 border border-zinc-700",
          ].join(" ")}
        >
          {isRecording ? <StopIcon /> : isSpeaking ? <StopIcon /> : <MicIcon />}
        </button>
      </div>
    </div>
  );
}

function MicIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth={1.75}
      strokeLinecap="round"
      strokeLinejoin="round"
      className="w-7 h-7 text-zinc-300"
      aria-hidden="true"
    >
      <rect x="9" y="3" width="6" height="11" rx="3" />
      <path d="M5 10a7 7 0 0 0 14 0" />
      <line x1="12" y1="19" x2="12" y2="22" />
      <line x1="8" y1="22" x2="16" y2="22" />
    </svg>
  );
}

function StopIcon() {
  return (
    <svg
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 24 24"
      fill="currentColor"
      className="w-6 h-6 text-white"
      aria-hidden="true"
    >
      <rect x="6" y="6" width="12" height="12" rx="2" />
    </svg>
  );
}
