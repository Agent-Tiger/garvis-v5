"use client";

import { useState, useRef, useCallback, useEffect } from "react";
import type { Citation, PipelineState, TranscriptEntry } from "@/types";
import { VoiceActivityDetector } from "@/lib/voice/vad";
import { validateAudio, isWebAudioSupported } from "@/lib/voice/audioAnalysis";
import { BACKEND_URL, getUserId } from "@/lib/utils";
import { supabase } from "@/lib/supabase";

export function useVoiceSession() {
  const [pipelineState, setPipelineState] = useState<PipelineState>("idle");
  const [transcript, setTranscript] = useState<TranscriptEntry[]>([]);
  const [isRecording, setIsRecording] = useState(false);
  const [micAnalyserNode, setMicAnalyserNode] = useState<AnalyserNode | null>(null);
  const [citations, setCitations] = useState<Citation[]>([]);
  const [ttsProvider, setTtsProvider] = useState<"cartesia" | "elevenlabs">("elevenlabs");

  // Hands-free mode state
  const [handsFreeEnabled, setHandsFreeEnabled] = useState(false);
  const [vadAnalyserNode, setVadAnalyserNode] = useState<AnalyserNode | null>(null);

  const recorderRef         = useRef<MediaRecorder | null>(null);
  const chunksRef           = useRef<Blob[]>([]);
  const audioCtxRef         = useRef<AudioContext | null>(null);
  const historyRef          = useRef<object[]>([]);
  const currentAudio        = useRef<HTMLAudioElement | null>(null);
  const userIdRef           = useRef<string>("guest");
  const sessionIdRef        = useRef<string>(crypto.randomUUID());
  const ttsSourcesRef       = useRef<AudioBufferSourceNode[]>([]);
  const nextStartTimeRef    = useRef<number>(0);
  const ttsIdleTimerRef     = useRef<ReturnType<typeof setTimeout> | null>(null);

  // Hands-free refs
  const vadRef              = useRef<VoiceActivityDetector | null>(null);
  const persistentStreamRef = useRef<MediaStream | null>(null);
  const canRecordRef        = useRef<boolean>(true);   // false during pipeline processing
  const shouldSubmitRef     = useRef<boolean>(true);   // false when VAD rejects audio
  const pipelineStateRef    = useRef<PipelineState>("idle"); // always-current for callbacks

  // Keep pipelineStateRef in sync
  useEffect(() => {
    pipelineStateRef.current = pipelineState;
  }, [pipelineState]);

  // Resolve user ID on mount (needs browser localStorage)
  useEffect(() => {
    userIdRef.current = getUserId();
  }, []);

  // On mount, restore or create session ID so history survives page refresh
  useEffect(() => {
    const stored = localStorage.getItem("garvis_session_id");
    if (stored) {
      sessionIdRef.current = stored;
    } else {
      localStorage.setItem("garvis_session_id", sessionIdRef.current);
    }
  }, []);

  // On mount, reload conversation history from Redis if a session exists
  useEffect(() => {
    const storedSessionId = localStorage.getItem("garvis_session_id");
    if (!storedSessionId) return;
    const userId = getUserId();

    fetch(`${BACKEND_URL}/api/session/history?session_id=${storedSessionId}&user_id=${userId}&limit=20`)
      .then((r) => r.json())
      .then((data) => {
        if (!data.turns || data.turns.length === 0) return;
        // Rebuild historyRef in Gemini format
        const rebuilt: object[] = [];
        for (const turn of data.turns) {
          if (turn.user) rebuilt.push({ role: "user", parts: [{ text: turn.user }] });
          if (turn.assistant) rebuilt.push({ role: "model", parts: [{ text: turn.assistant }] });
        }
        historyRef.current = rebuilt;
        // Also rebuild transcript display
        for (const turn of data.turns) {
          if (turn.user) addEntry("user", turn.user);
          if (turn.assistant) addEntry("assistant", turn.assistant);
        }
      })
      .catch(() => {}); // silent fail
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

  const stopTtsPlayback = useCallback(() => {
    if (ttsIdleTimerRef.current !== null) {
      clearTimeout(ttsIdleTimerRef.current);
      ttsIdleTimerRef.current = null;
    }
    for (const src of ttsSourcesRef.current) {
      try { src.stop(); } catch { /* already ended */ }
    }
    ttsSourcesRef.current = [];
    nextStartTimeRef.current = 0;
    if (currentAudio.current) {
      currentAudio.current.pause();
      currentAudio.current = null;
    }
  }, []);

  const schedulePcmChunk = useCallback((base64: string) => {
    let ctx = audioCtxRef.current;
    if (!ctx || ctx.state === "closed") {
      ctx = new AudioContext();
      audioCtxRef.current = ctx;
    }
    if (ctx.state === "suspended") ctx.resume();

    const binary = atob(base64);
    const bytes = new Uint8Array(binary.length);
    for (let i = 0; i < binary.length; i++) bytes[i] = binary.charCodeAt(i);
    const int16 = new Int16Array(bytes.buffer);
    const float32 = new Float32Array(int16.length);
    for (let i = 0; i < int16.length; i++) float32[i] = int16[i] / 32768.0;

    const buffer = ctx.createBuffer(1, float32.length, 22050);
    buffer.copyToChannel(float32, 0);
    const source = ctx.createBufferSource();
    source.buffer = buffer;
    source.connect(ctx.destination);

    const startTime = Math.max(ctx.currentTime, nextStartTimeRef.current);
    source.start(startTime);
    nextStartTimeRef.current = startTime + buffer.duration;
    ttsSourcesRef.current.push(source);
  }, []);

  /**
   * startRecording — accepts an optional pre-existing stream for hands-free mode.
   * When existingStream is provided, we skip getUserMedia and don't stop tracks on onstop.
   */
  const startRecording = useCallback(async (existingStream?: MediaStream) => {
    if (isRecording) return;

    let stream: MediaStream;
    if (existingStream) {
      stream = existingStream;
    } else {
      try {
        stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      } catch (err) {
        console.error("[Garvis] Mic access denied:", err);
        return;
      }
    }

    const isHandsFree = !!existingStream;

    // Set up a separate AnalyserNode for the waveform visualizer (manual mode only;
    // hands-free uses vadAnalyserNode from the VAD for visualization)
    if (!isHandsFree) {
      const ctx = audioCtxRef.current ?? new AudioContext();
      audioCtxRef.current = ctx;
      if (ctx.state === "suspended") await ctx.resume();
      const analyser = ctx.createAnalyser();
      ctx.createMediaStreamSource(stream).connect(analyser);
      setMicAnalyserNode(analyser);
    }

    chunksRef.current = [];
    const recorder = new MediaRecorder(stream);

    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) chunksRef.current.push(e.data);
    };

    recorder.onstop = async () => {
      // In manual mode, stop stream tracks and clear visualizer
      if (!isHandsFree) {
        stream.getTracks().forEach((t) => t.stop());
        setMicAnalyserNode(null);
      }

      // VAD may set shouldSubmitRef=false to discard without sending
      if (!shouldSubmitRef.current) {
        setPipelineState("idle");
        shouldSubmitRef.current = true;
        return;
      }

      // Gate: prevent VAD from re-triggering during pipeline
      canRecordRef.current = false;
      vadRef.current?.disable();

      setPipelineState("thinking");

      const blob = new Blob(chunksRef.current, { type: "audio/webm" });
      const form = new FormData();
      form.append("audio",        blob, "audio.webm");
      form.append("user_id",      userIdRef.current);
      form.append("session_id",   sessionIdRef.current);
      form.append("tts_provider", ttsProvider);

      // Get auth token if user is signed in
      const { data: { session: authSession } } = await supabase.auth.getSession();
      const authHeaders: Record<string, string> = {};
      if (authSession?.access_token) {
        authHeaders["Authorization"] = `Bearer ${authSession.access_token}`;
      }

      try {
        const res = await fetch(`${BACKEND_URL}/api/voice/stream`, {
          method: "POST",
          body: form,
          headers: authHeaders,
        });

        if (!res.ok || !res.body) throw new Error(`HTTP ${res.status}`);

        const reader = res.body.getReader();
        const decoder = new TextDecoder();
        let buffer = "";

        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n");
          buffer = lines.pop() ?? "";

          for (const line of lines) {
            if (!line.startsWith("data: ")) continue;
            try {
              const event = JSON.parse(line.slice(6));

              if (event.type === "ignored") {
                setPipelineState("idle");
              } else if (event.type === "transcript") {
                addEntry("user", event.text);
              } else if (event.type === "response") {
                if (event.text) {
                  addEntry("assistant", event.text);
                }
                setCitations(Array.isArray(event.citations) ? event.citations : []);
              } else if (event.type === "audio_chunk") {
                if (pipelineStateRef.current !== "speaking") setPipelineState("speaking");
                schedulePcmChunk(event.data);
              } else if (event.type === "audio_done") {
                const ctx = audioCtxRef.current;
                if (ctx && nextStartTimeRef.current > ctx.currentTime) {
                  const remaining = (nextStartTimeRef.current - ctx.currentTime) * 1000 + 100;
                  ttsIdleTimerRef.current = setTimeout(() => {
                    ttsSourcesRef.current = [];
                    nextStartTimeRef.current = 0;
                    setPipelineState("idle");
                  }, remaining);
                } else {
                  ttsSourcesRef.current = [];
                  nextStartTimeRef.current = 0;
                  setPipelineState("idle");
                }
              } else if (event.type === "audio") {
                // Fallback for batch /api/voice endpoint
                setPipelineState("speaking");
                await playAudio(event.data);
              } else if (event.type === "done") {
                setPipelineState("idle");
              }
            } catch {
              // skip malformed SSE line
            }
          }
        }
      } catch (err) {
        console.error("[Garvis] voice stream error:", err);
      }

      setPipelineState("idle");

      // Re-arm VAD after pipeline completes
      canRecordRef.current = true;
      vadRef.current?.enable();
    };

    recorder.start();
    recorderRef.current = recorder;
    setIsRecording(true);
    setPipelineState("listening");
  }, [isRecording, addEntry, ttsProvider]);

  const stopRecording = useCallback(() => {
    if (recorderRef.current && recorderRef.current.state === "recording") {
      recorderRef.current.stop();
    }
    recorderRef.current = null;
    setIsRecording(false);
  }, []);

  const interrupt = useCallback(() => {
    stopTtsPlayback();
    setPipelineState("idle");
    // Re-arm VAD immediately — user interrupted, so pipeline is done
    canRecordRef.current = true;
    vadRef.current?.enable();
  }, [stopTtsPlayback]);

  // ─── Hands-free VAD callbacks ────────────────────────────────────────────

  const onSpeechStart = useCallback(() => {
    // Barge-in: if Garvis is speaking, interrupt first then record
    if (pipelineStateRef.current === "speaking") {
      stopTtsPlayback();
      setPipelineState("idle");
      canRecordRef.current = true;
    }

    if (!canRecordRef.current) return;

    shouldSubmitRef.current = true;
    startRecording(persistentStreamRef.current ?? undefined);
  }, [startRecording]);

  const onSpeechEnd = useCallback(
    (samples: Float32Array, durationMs: number, ambientRms: number) => {
      const result = validateAudio(samples, durationMs, ambientRms);
      if (!result.valid) {
        console.debug("[VAD] rejected:", result.reason);
        shouldSubmitRef.current = false;
        stopRecording(); // onstop will bail due to shouldSubmitRef=false
        return;
      }
      stopRecording(); // normal path → SSE pipeline
    },
    [stopRecording],
  );

  // ─── Enable / disable hands-free ────────────────────────────────────────

  const enableHandsFree = useCallback(async () => {
    if (handsFreeEnabled) return;

    if (!isWebAudioSupported()) {
      console.warn("[VAD] Web Audio API not supported in this browser");
      return;
    }

    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch (err) {
      console.error("[VAD] Mic permission denied:", err);
      return;
    }

    persistentStreamRef.current = stream;

    const ctx = audioCtxRef.current ?? new AudioContext();
    audioCtxRef.current = ctx;
    if (ctx.state === "suspended") await ctx.resume();

    const vad = new VoiceActivityDetector(stream, ctx, {
      onSpeechStart,
      onSpeechEnd,
    });

    vadRef.current = vad;
    vad.start();

    // Expose VAD's analyser node for the waveform visualizer
    setVadAnalyserNode(vad.analyserNode);
    setHandsFreeEnabled(true);
  }, [handsFreeEnabled, onSpeechStart, onSpeechEnd]);

  const disableHandsFree = useCallback(() => {
    vadRef.current?.destroy();
    vadRef.current = null;

    persistentStreamRef.current?.getTracks().forEach((t) => t.stop());
    persistentStreamRef.current = null;

    setVadAnalyserNode(null);
    setHandsFreeEnabled(false);

    // If mid-recording when toggled off, stop gracefully
    if (isRecording) stopRecording();
  }, [isRecording, stopRecording]);

  // ─── Session management ────────────────────────────────────────────────

  const clearConversation = useCallback(() => {
    const newId = crypto.randomUUID();
    sessionIdRef.current = newId;
    localStorage.setItem("garvis_session_id", newId);
    historyRef.current = [];
    setTranscript([]);
    setCitations([]);
    stopTtsPlayback();
    setPipelineState("idle");
  }, [stopTtsPlayback]);

  const loadSession = useCallback(async (targetSessionId: string) => {
    sessionIdRef.current = targetSessionId;
    localStorage.setItem("garvis_session_id", targetSessionId);
    historyRef.current = [];
    setTranscript([]);
    setCitations([]);

    try {
      const userId = getUserId();
      const res = await fetch(
        `${BACKEND_URL}/api/session/history?session_id=${targetSessionId}&user_id=${userId}&limit=20`
      );
      const data = await res.json();
      if (data.turns && data.turns.length > 0) {
        const rebuilt: object[] = [];
        for (const turn of data.turns) {
          if (turn.user) rebuilt.push({ role: "user", parts: [{ text: turn.user }] });
          if (turn.assistant) rebuilt.push({ role: "model", parts: [{ text: turn.assistant }] });
        }
        historyRef.current = rebuilt;
        for (const turn of data.turns) {
          if (turn.user) addEntry("user", turn.user);
          if (turn.assistant) addEntry("assistant", turn.assistant);
        }
      }
    } catch {
      // silent fail
    }
  }, [addEntry, stopTtsPlayback]);

  return {
    pipelineState,
    transcript,
    isRecording,
    startRecording,
    stopRecording,
    interrupt,
    micAnalyserNode,
    citations,
    ttsProvider,
    setTtsProvider,
    // Hands-free
    handsFreeEnabled,
    enableHandsFree,
    disableHandsFree,
    vadAnalyserNode,
    // Session management
    sessionId: sessionIdRef.current,
    clearConversation,
    loadSession,
  };
}
