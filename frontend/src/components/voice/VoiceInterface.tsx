"use client";

import { useState } from "react";
import Link from "next/link";
import { useVoiceSession } from "@/hooks/useVoiceSession";
import { WaveformVisualizer } from "./WaveformVisualizer";
import { StatusIndicator } from "./StatusIndicator";
import { VoiceButton } from "./VoiceButton";
import { TranscriptPanel } from "@/components/TranscriptPanel";
import { SourceDrawer } from "@/components/SourceDrawer";

export function VoiceInterface() {
  const [drawerOpen, setDrawerOpen] = useState(false);

  const {
    pipelineState,
    transcript,
    isRecording,
    startRecording,
    stopRecording,
    interrupt,
    micAnalyserNode,
    ttsAnalyserNode,
    citations,
  } = useVoiceSession();

  const isListening = pipelineState === "listening" || isRecording;
  const isSpeaking = pipelineState === "speaking";

  // Show mic waveform while listening, TTS waveform while speaking
  const activeAnalyser = isListening
    ? micAnalyserNode
    : isSpeaking
    ? ttsAnalyserNode
    : null;
  const waveformActive = isListening || isSpeaking;

  return (
    <>
      <div className="flex flex-col h-full w-full max-w-lg mx-auto">
        {/* Top nav bar */}
        <nav className="flex items-center justify-end gap-3 px-4 py-3 border-b border-zinc-900">
          <Link
            href="/chat"
            className="text-zinc-600 hover:text-zinc-400 transition-colors"
            aria-label="Chat"
          >
            <HomeIcon />
          </Link>
          <Link
            href="/documents"
            className="text-zinc-600 hover:text-zinc-400 transition-colors"
            aria-label="Documents"
          >
            <DocumentsIcon />
          </Link>
          <Link
            href="/settings"
            className="text-zinc-600 hover:text-zinc-400 transition-colors"
            aria-label="Settings"
          >
            <SettingsIcon />
          </Link>
        </nav>

        {/* Top area: branding + waveform + status */}
        <div className="flex flex-col items-center gap-4 pt-10 pb-6 px-4 border-b border-zinc-900">
          {/* Logo / Wordmark */}
          <div className="flex items-center gap-2 mb-2">
            <GarvisLogo />
            <span className="text-xl font-semibold text-white tracking-tight">
              Garvis
            </span>
          </div>

          {/* Waveform */}
          <WaveformVisualizer
            analyserNode={activeAnalyser}
            active={waveformActive}
          />

          {/* Pipeline state indicator */}
          <StatusIndicator state={pipelineState} />
        </div>

        {/* Middle: Transcript */}
        <TranscriptPanel transcript={transcript} />

        {/* Bottom: Voice button */}
        <div className="flex flex-col items-center pb-10 pt-6 border-t border-zinc-900">
          <VoiceButton
            isRecording={isRecording}
            pipelineState={pipelineState}
            onStart={pipelineState === "speaking" ? interrupt : startRecording}
            onStop={stopRecording}
          />
        </div>
      </div>

      {/* Sources drawer */}
      <SourceDrawer
        citations={citations}
        intent=""
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />

      {/* Floating sources button — only shown when citations exist */}
      {citations.length > 0 && (
        <button
          onClick={() => setDrawerOpen(true)}
          className="fixed bottom-8 right-8 z-40 flex items-center gap-2 rounded-full bg-zinc-800 border border-zinc-700 px-4 py-2.5 text-sm font-medium text-white shadow-lg hover:bg-zinc-700 transition-colors"
          aria-label={`View ${citations.length} source${citations.length !== 1 ? "s" : ""}`}
        >
          <svg
            width="16"
            height="16"
            viewBox="0 0 16 16"
            fill="none"
            xmlns="http://www.w3.org/2000/svg"
            aria-hidden="true"
          >
            <path
              d="M2 4h12M2 8h8M2 12h5"
              stroke="currentColor"
              strokeWidth="1.5"
              strokeLinecap="round"
            />
          </svg>
          Sources
          <span className="inline-flex items-center justify-center h-5 min-w-[20px] rounded-full bg-white text-zinc-950 text-xs font-bold px-1">
            {citations.length}
          </span>
        </button>
      )}
    </>
  );
}

function GarvisLogo() {
  return (
    <svg
      width="28"
      height="28"
      viewBox="0 0 28 28"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <circle cx="14" cy="14" r="13" stroke="white" strokeWidth="1.5" />
      {/* Sound wave lines */}
      <line
        x1="8"
        y1="14"
        x2="8"
        y2="14"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <line
        x1="10"
        y1="11"
        x2="10"
        y2="17"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <line
        x1="13"
        y1="9"
        x2="13"
        y2="19"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <line
        x1="16"
        y1="11"
        x2="16"
        y2="17"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
      />
      <line
        x1="19"
        y1="14"
        x2="19"
        y2="14"
        stroke="white"
        strokeWidth="2"
        strokeLinecap="round"
      />
    </svg>
  );
}

function HomeIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M3 8.5L10 2.5L17 8.5V17C17 17.552 16.552 18 16 18H13V13H7V18H4C3.448 18 3 17.552 3 17V8.5Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function DocumentsIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <path
        d="M5 3H12.5L16 6.5V17C16 17.552 15.552 18 15 18H5C4.448 18 4 17.552 4 17V4C4 3.448 4.448 3 5 3Z"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M12 3V7H16"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinejoin="round"
      />
      <path
        d="M7 11H13M7 14H11"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );
}

function SettingsIcon() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 20 20"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <circle cx="10" cy="10" r="2.5" stroke="currentColor" strokeWidth="1.5" />
      <path
        d="M10 2.5V4M10 16V17.5M17.5 10H16M4 10H2.5M15.303 4.697L14.243 5.757M5.757 14.243L4.697 15.303M15.303 15.303L14.243 14.243M5.757 5.757L4.697 4.697"
        stroke="currentColor"
        strokeWidth="1.5"
        strokeLinecap="round"
      />
    </svg>
  );
}
