/**
 * Convert a Float32Array of audio samples to Int16Array PCM.
 * Samples are clamped to [-1, 1] before scaling to avoid overflow.
 */
export function float32ToInt16(input: Float32Array): Int16Array {
  const output = new Int16Array(input.length);
  for (let i = 0; i < input.length; i++) {
    const sample = Math.max(-1, Math.min(1, input[i]));
    output[i] = Math.round(sample * 32767);
  }
  return output;
}

/**
 * Convert an Int16Array PCM buffer to Float32Array.
 * Useful for feeding raw PCM into the Web Audio API.
 */
export function int16ToFloat32(input: Int16Array): Float32Array {
  const output = new Float32Array(input.length);
  for (let i = 0; i < input.length; i++) {
    output[i] = input[i] / 32768;
  }
  return output;
}
