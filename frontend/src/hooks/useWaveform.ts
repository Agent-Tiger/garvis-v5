"use client";

import { useRef, useCallback, useEffect, RefObject } from "react";

export function useWaveform(
  analyserNode: AnalyserNode | null,
  canvasRef: RefObject<HTMLCanvasElement | null>
) {
  const rafRef = useRef<number | null>(null);
  const isActiveRef = useRef(false);
  // Keep the latest analyserNode in a ref so the RAF loop always sees it
  const analyserRef = useRef<AnalyserNode | null>(analyserNode);

  useEffect(() => {
    analyserRef.current = analyserNode;
  }, [analyserNode]);

  const drawFrame = useCallback(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const { width, height } = canvas;
    ctx.clearRect(0, 0, width, height);

    const currentAnalyser = analyserRef.current;

    if (!currentAnalyser || !isActiveRef.current) {
      // Draw a flat centre line when inactive
      ctx.beginPath();
      ctx.strokeStyle = "rgba(113, 113, 122, 0.4)"; // zinc-500 at low opacity
      ctx.lineWidth = 1.5;
      ctx.moveTo(0, height / 2);
      ctx.lineTo(width, height / 2);
      ctx.stroke();
      return;
    }

    const bufferLength = currentAnalyser.frequencyBinCount;
    const dataArray = new Uint8Array(bufferLength);
    currentAnalyser.getByteTimeDomainData(dataArray);

    ctx.beginPath();
    ctx.strokeStyle = "rgba(255, 255, 255, 0.85)";
    ctx.lineWidth = 1.5;
    ctx.lineJoin = "round";

    const sliceWidth = width / bufferLength;
    let x = 0;

    for (let i = 0; i < bufferLength; i++) {
      const v = dataArray[i] / 128.0;
      const y = (v * height) / 2;

      if (i === 0) {
        ctx.moveTo(x, y);
      } else {
        ctx.lineTo(x, y);
      }

      x += sliceWidth;
    }

    ctx.lineTo(width, height / 2);
    ctx.stroke();
  }, [canvasRef]);

  const loop = useCallback(() => {
    drawFrame();
    if (isActiveRef.current) {
      rafRef.current = requestAnimationFrame(loop);
    }
  }, [drawFrame]);

  const startDrawing = useCallback(() => {
    if (isActiveRef.current) return;
    isActiveRef.current = true;
    rafRef.current = requestAnimationFrame(loop);
  }, [loop]);

  const stopDrawing = useCallback(() => {
    isActiveRef.current = false;
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
    // Draw the final flat line
    drawFrame();
  }, [drawFrame]);

  return { startDrawing, stopDrawing };
}
