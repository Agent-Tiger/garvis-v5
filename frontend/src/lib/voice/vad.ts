import { VAD_CONFIG } from "./config";
import { computeRms } from "./audioAnalysis";

type VadPhase = "idle" | "speaking" | "silence" | "cooldown";

export interface VadCallbacks {
  onSpeechStart: () => void;
  onSpeechEnd: (samples: Float32Array, durationMs: number, ambientRms: number) => void;
}

/**
 * VoiceActivityDetector — plain TypeScript class (not a React hook).
 *
 * State machine:
 *   IDLE → SPEAKING → SILENCE → COOLDOWN → IDLE
 *            ↑____________|   (energy rises during SILENCE resets timer)
 *
 * Owns the RAF loop and its own AnalyserNode. The caller-supplied AudioContext
 * and MediaStream are NOT destroyed here — lifetime is managed by the caller.
 */
export class VoiceActivityDetector {
  private phase: VadPhase = "idle";
  private enabled = true;

  private analyser: AnalyserNode;
  private source: MediaStreamAudioSourceNode;

  private rafId: number | null = null;

  // Ambient baseline — rolling window, 75th-pct used as ambient RMS
  private ambientWindow: number[] = [];

  // Per-utterance tracking
  private speechStartTime = 0;
  private silenceStartTime = 0;
  private cooldownStartTime = 0;
  // Accumulated as number[] during speaking+silence, converted once at submit
  private speechSamples: number[] = [];
  private readonly MAX_SAMPLES = 30 * 60 * 1024; // ~30s cap

  private callbacks: VadCallbacks;

  constructor(stream: MediaStream, audioCtx: AudioContext, callbacks: VadCallbacks) {
    this.callbacks = callbacks;

    this.analyser = audioCtx.createAnalyser();
    this.analyser.fftSize = VAD_CONFIG.FFT_SIZE;
    this.analyser.smoothingTimeConstant = VAD_CONFIG.SMOOTHING_TIME_CONSTANT;

    this.source = audioCtx.createMediaStreamSource(stream);
    this.source.connect(this.analyser);
  }

  /** Re-arm the detector after a pipeline round-trip completes. */
  enable() {
    this.enabled = true;
  }

  /** Gate the detector during pipeline processing / TTS playback. */
  disable() {
    this.enabled = false;
  }

  /** Start the RAF loop. */
  start() {
    if (this.rafId !== null) return;
    this.rafId = requestAnimationFrame(this.tick);
  }

  /** Pause the RAF loop (analyser stays connected). */
  stop() {
    if (this.rafId !== null) {
      cancelAnimationFrame(this.rafId);
      this.rafId = null;
    }
  }

  /** Stop + disconnect analyser. Call when disabling hands-free mode. */
  destroy() {
    this.stop();
    try {
      this.source.disconnect(this.analyser);
    } catch {
      // already disconnected
    }
  }

  /** Expose analyser node so caller can connect a waveform visualizer. */
  get analyserNode(): AnalyserNode {
    return this.analyser;
  }

  private tick = () => {
    const binCount = this.analyser.frequencyBinCount; // FFT_SIZE / 2 = 1024
    const byteBuf = new Uint8Array(binCount);
    this.analyser.getByteTimeDomainData(byteBuf);

    // Convert Uint8 [0,255] → Float32 [-1,1]  (128 = silence)
    const f32 = new Float32Array(binCount);
    for (let i = 0; i < binCount; i++) f32[i] = (byteBuf[i] - 128) / 128;
    const rms = computeRms(f32);

    const now = Date.now();

    switch (this.phase) {
      case "idle": {
        this.updateAmbient(rms);
        const ambient = this.getAmbient();
        const threshold = Math.max(
          VAD_CONFIG.SPEECH_THRESHOLD,
          ambient * VAD_CONFIG.SUSTAINED_ABOVE_AMBIENT_MULTIPLIER,
        );
        if (this.enabled && rms > threshold) {
          this.enterSpeaking(f32, now);
        }
        break;
      }

      case "speaking": {
        this.collectSamples(f32);
        if (rms < VAD_CONFIG.SPEECH_THRESHOLD) {
          this.enterSilence(now);
        }
        break;
      }

      case "silence": {
        this.collectSamples(f32);
        if (rms > VAD_CONFIG.SPEECH_THRESHOLD) {
          // Voice returned — extend utterance, back to SPEAKING
          this.phase = "speaking";
          this.silenceStartTime = 0;
        } else if (now - this.silenceStartTime > VAD_CONFIG.SILENCE_DURATION_MS) {
          this.submit(now);
        }
        break;
      }

      case "cooldown": {
        if (now - this.cooldownStartTime > VAD_CONFIG.COOLDOWN_MS) {
          this.phase = "idle";
          this.ambientWindow = []; // fresh baseline after each utterance
        }
        break;
      }
    }

    this.rafId = requestAnimationFrame(this.tick);
  };

  private enterSpeaking(initialSamples: Float32Array, now: number) {
    this.phase = "speaking";
    this.speechStartTime = now;
    this.silenceStartTime = 0;
    this.speechSamples = Array.from(initialSamples);
    this.callbacks.onSpeechStart();
  }

  private enterSilence(now: number) {
    this.phase = "silence";
    this.silenceStartTime = now;
  }

  private collectSamples(f32: Float32Array) {
    if (this.speechSamples.length < this.MAX_SAMPLES) {
      for (let i = 0; i < f32.length; i++) this.speechSamples.push(f32[i]);
    }
  }

  private submit(now: number) {
    const durationMs = now - this.speechStartTime;
    const samples = new Float32Array(this.speechSamples);
    const ambientRms = this.getAmbient();

    this.phase = "cooldown";
    this.cooldownStartTime = now;
    this.speechSamples = [];

    this.callbacks.onSpeechEnd(samples, durationMs, ambientRms);
  }

  private updateAmbient(rms: number) {
    this.ambientWindow.push(rms);
    if (this.ambientWindow.length > VAD_CONFIG.AMBIENT_BASELINE_WINDOW_SIZE) {
      this.ambientWindow.shift();
    }
  }

  private getAmbient(): number {
    if (this.ambientWindow.length < 10) return 0; // not enough data yet
    const sorted = [...this.ambientWindow].sort((a, b) => a - b);
    // 75th percentile: robust to occasional loud frames during baseline collection
    return sorted[Math.floor(sorted.length * 0.75)];
  }
}
