"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import type { Citation, PipelineState, TranscriptEntry } from "@/types";

const BACKEND_URL =
  process.env.NEXT_PUBLIC_BACKEND_URL ?? "http://localhost:8000";

/** Persistent anonymous user ID — survives page refresh. */
function getUserId(): string {
  if (typeof window === "undefined") return "guest";
  const key = "garvis_user_id";
  let id = localStorage.getItem(key);
  if (!id) {
    id = crypto.randomUUID();
    localStorage.setItem(key, id);
  }
  return id;
}

export function useVoiceSession() {
  const [pipelineState, setPipelineState] = useState<PipelineState>("idle");
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [isRecording, setIsRecording] = useState(false);
  const [micAnalyserNode, setMicAnalyserNode] = useState<AnalyserNode | null>(null);
  const [citations, setCitations] = useState<Citation[]>([]);

  const recorderRef  = useRef<MediaRecorder | null>(null);
  const chunksRef    = useRef<Blob[]>([]);
  const audioCtxRef  = useRef<AudioContext | null>(null);
  const historyRef   = useRef<object[]>([]);
  const currentAudio = useRef<HTMLAudioElement | null>(null);
  const userIdRef    = useRef<string>("guest");
  const sessionIdRef = useRef<string>(crypto.randomUUID());

  // Resolve user ID on mount (needs browser localStorage)
  useEffect(() => {
    userIdRef.current = getUserId();
  }, []);

  const addEntry = useCallback((role: "user" | "assistant", text: string) => {
    const entry: TranscriptEntry = {
      id: crypto.randomUUID(),
      role,
      text,
      timestamp: new Date(),
    };
    setTranscript((prev) => [...prev, entry]);
  }, []);

  const playAudio = (b64: string): Promise<void> =>
    new Promise((resolve) => {
      const binary = atob(b64);
      const buf = new Uint8Array(binary.length);
      for (let i = 0; i < binary.length; i++) buf[i] = binary.charCodeAt(i);
      const blob = new Blob([buf], { type: "audio/wav" });
      const url  = URL.createObjectURL(blob);
      const audio = new Audio(url);
      currentAudio.current = audio;
      audio.onended = () => { URL.revokeObjectURL(url); resolve(); };
      audio.onerror = () => { URL.revokeObjectURL(url); resolve(); };
      audio.play().catch(() => resolve());
    });

  const startRecording = useCallback(async () => {
    if (isRecording) return;

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      console.error("[Garvis] Mic access denied:", err);
      return;
    }

    // Set up AnalyserNode for the waveform visualizer
    const ctx = audioCtxRef.current ?? new AudioContext();
    audioCtxRef.current = ctx;
    if (ctx.state === "suspended") await ctx.resume();
    const analyser = ctx.createAnalyser();
    ctx.createMediaStreamSource(stream).connect(analyser);
    setMicAnalyserNode(analyser);

    chunksRef.current = [];
    const recorder = new MediaRecorder(stream);

    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data);
    };

    recorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      setMicAnalyserNode(null);
      setPipelineState("thinking");

      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      const form = new FormData();
      form.append("audio",      blob, "audio.webm");
      form.append("history",    JSON.stringify(historyRef.current.slice(-10)));
      form.append("user_id",    userIdRef.current);
      form.append("session_id", sessionIdRef.current);

      try {
        const res  = await fetch(`${BACKEND_URL}/api/voice`, { method: "POST", body: form });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();

        if (data.ignored) {
          setPipelineState("idle");
          return;
        }

        // Update citations from web search / financial / document QA
        setCitations(Array.isArray(data.citations) ? data.citations : []);

        if (data.transcript) {
          addEntry("user", data.transcript);
          historyRef.current.push({ role: "user", parts: [{ text: data.transcript }] });
        }
        if (data.response) {
          addEntry("assistant", data.response);
          historyRef.current.push({ role: "model", parts: [{ text: data.response }] });
        }
        if (data.audio) {
          setPipelineState("speaking");
          await playAudio(data.audio);
        }
      } catch (err) {
        console.error("[Garvis] voice error:", err);
      }

      setPipelineState("idle");
    };

    recorder.start();
    recorderRef.current = recorder;
    setIsRecording(true);
    setPipelineState("listening");
  }, [isRecording, addEntry]);

  const stopRecording = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state === "recording") {
      recorderRef.current.stop();
    }
    recorderRef.current = null;
    setIsRecording(false);
  }, []);

  const interrupt = useCallback(() => {
    if (currentAudio.current) {
      currentAudio.current.pause();
      currentAudio.current = null;
    }
    setPipelineState("idle");
  }, []);

  return {
    pipelineState,
    transcript,
    isRecording,
    startRecording,
    stopRecording,
    interrupt,
    micAnalyserNode,
    ttsAnalyserNode: null as AnalyserNode | null,
    citations,
  };
}
