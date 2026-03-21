"use client";

import { useState } from "react";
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
    ttsProvider,
    setTtsProvider,
    handsFreeEnabled,
    enableHandsFree,
    disableHandsFree,
    vadAnalyserNode,
  } = useVoiceSession();

  const isListening    = pipelineState === "listening" || isRecording;
  const isSpeaking     = pipelineState === "speaking";
  const waveformActive = isListening || isSpeaking || handsFreeEnabled;

  const activeAnalyser = isListening
    ? micAnalyserNode
    : isSpeaking
    ? ttsAnalyserNode
    : handsFreeEnabled
    ? vadAnalyserNode
    : null;

  return (
    <div
      style={{
        display: "flex",
        flexDirection: "column",
        height: "100%",
        width: "100%",
        background: "var(--bg)",
        overflow: "hidden",
      }}
    >
      {/* ── Conversation area ─────────────────────────── */}
      <div style={{ flex: 1, minHeight: 0, overflow: "hidden", display: "flex", flexDirection: "column" }}>
        {transcript.length === 0 ? (
          <EmptyState pipelineState={pipelineState} />
        ) : (
          <TranscriptPanel transcript={transcript} />
        )}
      </div>

      {/* ── Control bar ───────────────────────────────── */}
      <div
        style={{
          flexShrink: 0,
          borderTop: "1px solid var(--border)",
          background: "var(--bg)",
          padding: "1.25rem 2rem 2rem",
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          gap: "0.875rem",
        }}
      >
        {/* TTS Provider toggle */}
        <div
          style={{
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.55rem",
            letterSpacing: "0.1em",
            textTransform: "uppercase" as const,
            color: "var(--text3)",
          }}
        >
          <span style={{ color: ttsProvider === "cartesia" ? "var(--gold)" : "var(--text3)" }}>
            Cartesia
          </span>
          <button
            onClick={() => setTtsProvider(ttsProvider === "cartesia" ? "elevenlabs" : "cartesia")}
            style={{
              position: "relative",
              width: "36px",
              height: "18px",
              borderRadius: "9px",
              border: "1px solid var(--border)",
              background: ttsProvider === "elevenlabs" ? "var(--gold-dim)" : "var(--surface)",
              cursor: "pointer",
              padding: 0,
              transition: "background 0.2s",
            }}
            aria-label="Toggle TTS provider"
          >
            <span
              style={{
                position: "absolute",
                top: "2px",
                left: ttsProvider === "elevenlabs" ? "18px" : "2px",
                width: "12px",
                height: "12px",
                borderRadius: "50%",
                background: ttsProvider === "elevenlabs" ? "var(--gold)" : "var(--text3)",
                transition: "left 0.2s, background 0.2s",
              }}
            />
          </button>
          <span style={{ color: ttsProvider === "elevenlabs" ? "var(--gold)" : "var(--text3)" }}>
            ElevenLabs
          </span>
        </div>

        {/* Status */}
        <StatusIndicator state={pipelineState} handsFreeEnabled={handsFreeEnabled} />

        {/* Waveform */}
        <div style={{ height: "24px", display: "flex", alignItems: "center" }}>
          {waveformActive ? (
            <WaveformVisualizer analyserNode={activeAnalyser} active={waveformActive} />
          ) : (
            <div style={{ height: "1px", width: "100px", background: "var(--border)" }} />
          )}
        </div>

        {/* Voice button (includes hands-free toggle + mic + hint) */}
        <VoiceButton
          isRecording={isRecording}
          pipelineState={pipelineState}
          handsFreeEnabled={handsFreeEnabled}
          onStart={pipelineState === "speaking" ? interrupt : startRecording}
          onStop={stopRecording}
          onToggleHandsFree={handsFreeEnabled ? disableHandsFree : enableHandsFree}
        />
      </div>

      {/* ── Sources drawer ────────────────────────────── */}
      <SourceDrawer
        citations={citations}
        intent=""
        isOpen={drawerOpen}
        onClose={() => setDrawerOpen(false)}
      />

      {/* ── Sources button ────────────────────────────── */}
      {citations.length > 0 && (
        <button
          onClick={() => setDrawerOpen(true)}
          style={{
            position: "fixed",
            bottom: "7rem",
            right: "1.5rem",
            zIndex: 40,
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
            padding: "0.5rem 1rem",
            background: "var(--surface)",
            border: "1px solid var(--gold-dim)",
            borderRadius: "var(--radius)",
            color: "var(--gold)",
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.6rem",
            letterSpacing: "0.1em",
            textTransform: "uppercase" as const,
            cursor: "pointer",
          }}
        >
          Sources
          <span
            style={{
              display: "inline-flex",
              alignItems: "center",
              justifyContent: "center",
              width: "18px",
              height: "18px",
              borderRadius: "50%",
              background: "var(--gold)",
              color: "var(--bg)",
              fontSize: "0.6rem",
              fontWeight: 700,
            }}
          >
            {citations.length}
          </span>
        </button>
      )}
    </div>
  );
}

function EmptyState({ pipelineState }: { pipelineState: string }) {
  const isThinking = pipelineState === "thinking";

  return (
    <div
      style={{
        flex: 1,
        display: "flex",
        flexDirection: "column",
        alignItems: "center",
        justifyContent: "center",
        gap: "1.5rem",
        padding: "2rem",
        position: "relative",
      }}
    >
      {/* Subtle gold glow */}
      <div
        style={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          width: "320px",
          height: "320px",
          borderRadius: "50%",
          background: "radial-gradient(circle, rgba(181,159,74,0.05) 0%, transparent 70%)",
          pointerEvents: "none",
        }}
      />

      {/* Static waveform icon */}
      <div
        style={{
          display: "flex",
          alignItems: "center",
          gap: "3px",
          height: "24px",
          opacity: isThinking ? 1 : 0.3,
          position: "relative",
          zIndex: 1,
        }}
      >
        {[8, 16, 24, 16, 8].map((h, i) => (
          <div
            key={i}
            style={{
              width: "2px",
              height: `${h}px`,
              background: "var(--gold)",
              borderRadius: "1px",
            }}
          />
        ))}
      </div>

      {/* Prompt text */}
      <div style={{ textAlign: "center", position: "relative", zIndex: 1 }}>
        <h2
          style={{
            fontFamily: "'Instrument Serif', serif",
            fontSize: "clamp(1.5rem, 4vw, 2.25rem)",
            fontWeight: 400,
            color: "var(--text)",
            margin: "0 0 0.625rem",
            letterSpacing: "-0.01em",
          }}
        >
          {isThinking ? "Thinking…" : "Speak to Garvis"}
        </h2>
        <p
          style={{
            fontFamily: "'Space Mono', monospace",
            fontSize: "0.6rem",
            letterSpacing: "0.14em",
            textTransform: "uppercase",
            color: "var(--text3)",
            margin: 0,
          }}
        >
          {isThinking
            ? "Processing your request"
            : "Hold the button below or enable hands-free"}
        </p>
      </div>
    </div>
  );
}
