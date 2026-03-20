"use client";

import { useRef, useEffect } from "react";
import { useWaveform } from "@/hooks/useWaveform";

interface WaveformVisualizerProps {
  analyserNode: AnalyserNode | null;
  active: boolean;
  color?: string;
}

export function WaveformVisualizer({
  analyserNode,
  active,
}: WaveformVisualizerProps) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const { startDrawing, stopDrawing } = useWaveform(analyserNode, canvasRef);

  useEffect(() => {
    if (active) {
      startDrawing();
    } else {
      stopDrawing();
    }
    return () => {
      stopDrawing();
    };
  }, [active, startDrawing, stopDrawing]);

  return (
    <canvas
      ref={canvasRef}
      width={200}
      height={60}
      className="rounded"
      aria-hidden="true"
    />
  );
}
