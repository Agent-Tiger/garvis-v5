export const VAD_CONFIG = {
  // Energy detection
  SPEECH_THRESHOLD: 0.02,            // RMS floor to enter SPEAKING state
  SILENCE_DURATION_MS: 1100,         // Quiet hold before submitting utterance
  MIN_SPEECH_DURATION_MS: 350,       // Discard utterances shorter than this
  COOLDOWN_MS: 500,                  // Dead zone after submit before next IDLE

  // Pre-STT quality floor
  MIN_AVERAGE_RMS: 0.015,            // Absolute energy floor (silent room noise rejection)
  MIN_SPEECH_TO_AMBIENT_RATIO: 1.15, // Speech must be 15% louder than ambient baseline

  // Impulsive noise rejection (clicks, taps, coughs)
  IMPULSIVE_MAX_DURATION_MS: 500,    // Window to classify as impulsive
  IMPULSIVE_PEAK_TO_AVG_RATIO: 4,    // Spike:avg ratio indicating impulsive noise
  IMPULSIVE_MAX_AVG_RMS: 0.04,       // Avg energy cap for impulsive classification

  // Sustained-above-ambient check
  SUSTAINED_ABOVE_AMBIENT_MULTIPLIER: 1.35, // Frames must exceed ambient × this
  MIN_SUSTAINED_FRAME_FRACTION: 0.12,       // Fraction of frames that must be sustained

  // Ambient baseline tracking
  AMBIENT_BASELINE_WINDOW_SIZE: 75,  // ~1.25s of frames at 60fps (75th-pct = ambient)

  // Web Audio API tuning
  FFT_SIZE: 2048,                    // frequencyBinCount = 1024 samples per frame
  SMOOTHING_TIME_CONSTANT: 0.1,      // Low smoothing for accurate per-frame RMS
} as const;

export type VadConfig = typeof VAD_CONFIG;
