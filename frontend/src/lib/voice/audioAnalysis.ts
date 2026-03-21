import { VAD_CONFIG } from "./config";

export type AudioValidationResult =
  | { valid: true }
  | { valid: false; reason: "short_speech" | "low_energy" | "impulsive_noise" | "below_ambient" };

export function computeRms(samples: Float32Array): number {
  let sum = 0;
  for (let i = 0; i < samples.length; i++) sum += samples[i] * samples[i];
  return Math.sqrt(sum / samples.length);
}

// Peak RMS: max RMS across 1024-sample windows (robust to single-sample codec spikes)
function computePeakRms(samples: Float32Array): number {
  const windowSize = 1024;
  let peak = 0;
  for (let offset = 0; offset < samples.length; offset += windowSize) {
    const slice = samples.subarray(offset, Math.min(offset + windowSize, samples.length));
    const rms = computeRms(slice);
    if (rms > peak) peak = rms;
  }
  return peak;
}

// Count frames exceeding ambientRms × SUSTAINED_ABOVE_AMBIENT_MULTIPLIER
// Samples are treated as sequential 1024-sample frames (matching AnalyserNode FFT_SIZE / 2)
function countSustainedFrames(samples: Float32Array, ambientRms: number): number {
  const threshold = ambientRms * VAD_CONFIG.SUSTAINED_ABOVE_AMBIENT_MULTIPLIER;
  const windowSize = 1024;
  let sustained = 0;
  let total = 0;
  for (let offset = 0; offset < samples.length; offset += windowSize) {
    const slice = samples.subarray(offset, Math.min(offset + windowSize, samples.length));
    if (slice.length < windowSize / 2) break; // ignore tiny tail
    if (computeRms(slice) > threshold) sustained++;
    total++;
  }
  return total > 0 ? sustained / total : 0;
}

/**
 * Validate captured audio before sending to Deepgram.
 * Returns { valid: true } or { valid: false, reason } for logging/debug.
 *
 * @param samples  Float32Array accumulated during the utterance
 * @param durationMs  Wall-clock duration from speech-start to silence-end
 * @param ambientRms  75th-pct RMS collected during idle baseline
 */
export function validateAudio(
  samples: Float32Array,
  durationMs: number,
  ambientRms: number,
): AudioValidationResult {
  // Layer 1: Duration
  if (durationMs < VAD_CONFIG.MIN_SPEECH_DURATION_MS) {
    return { valid: false, reason: "short_speech" };
  }

  // Layer 2: Absolute energy floor
  const avgRms = computeRms(samples);
  if (avgRms < VAD_CONFIG.MIN_AVERAGE_RMS) {
    return { valid: false, reason: "low_energy" };
  }

  // Layer 3: Impulsive noise (short burst with high peak-to-avg ratio)
  const peakRms = computePeakRms(samples);
  if (
    durationMs < VAD_CONFIG.IMPULSIVE_MAX_DURATION_MS &&
    avgRms < VAD_CONFIG.IMPULSIVE_MAX_AVG_RMS &&
    peakRms / avgRms > VAD_CONFIG.IMPULSIVE_PEAK_TO_AVG_RATIO
  ) {
    return { valid: false, reason: "impulsive_noise" };
  }

  // Layer 4: Ambient-relative (must be meaningfully louder than background)
  if (ambientRms > 1e-6) {
    if (avgRms < ambientRms * VAD_CONFIG.MIN_SPEECH_TO_AMBIENT_RATIO) {
      return { valid: false, reason: "below_ambient" };
    }
    const sustainedFraction = countSustainedFrames(samples, ambientRms);
    if (sustainedFraction < VAD_CONFIG.MIN_SUSTAINED_FRAME_FRACTION) {
      return { valid: false, reason: "below_ambient" };
    }
  }

  return { valid: true };
}

export function isWebAudioSupported(): boolean {
  return (
    typeof window !== "undefined" &&
    ("AudioContext" in window || "webkitAudioContext" in window)
  );
}
