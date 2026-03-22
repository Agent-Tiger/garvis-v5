"use client";

import { useEffect, useRef, useCallback } from "react";
import type { PipelineState } from "@/types";

interface AsciiPersonProps {
  state?: PipelineState;
  width?: number;
  height?: number;
  className?: string;
}

/* ── 3-D geometry helpers ─────────────────────────────────── */

type V3 = [number, number, number];

function sphere(cx: number, cy: number, cz: number, r: number, n: number): V3[] {
  const pts: V3[] = [];
  for (let i = 0; i < n; i++) {
    // Fibonacci sphere — uniform distribution
    const phi   = Math.acos(1 - (2 * (i + 0.5)) / n);
    const theta = Math.PI * (1 + Math.sqrt(5)) * i;
    pts.push([
      cx + r * Math.sin(phi) * Math.cos(theta),
      cy + r * Math.sin(phi) * Math.sin(theta),
      cz + r * Math.cos(phi),
    ]);
  }
  return pts;
}

function cylinder(
  x1: number, y1: number, z1: number,
  x2: number, y2: number, z2: number,
  r: number, rings: number,
): V3[] {
  const pts: V3[] = [];
  const PER = 12;
  const dx = x2 - x1, dy = y2 - y1, dz = z2 - z1;
  const len = Math.sqrt(dx * dx + dy * dy + dz * dz);
  if (len < 1e-9) return pts;
  const nx = dx / len, ny = dy / len, nz = dz / len;

  // Perpendicular basis vectors
  let ux: number, uy: number, uz: number;
  if (Math.abs(nx) < 0.9) { ux = 0;  uy = nz;  uz = -ny; }
  else                     { ux = -nz; uy = 0;   uz = nx;  }
  const ul = Math.sqrt(ux * ux + uy * uy + uz * uz);
  ux /= ul; uy /= ul; uz /= ul;
  const vx = ny * uz - nz * uy;
  const vy = nz * ux - nx * uz;
  const vz = nx * uy - ny * ux;

  for (let i = 0; i <= rings; i++) {
    const t  = i / rings;
    const cx = x1 + t * dx, cy = y1 + t * dy, cz = z1 + t * dz;
    for (let j = 0; j < PER; j++) {
      const a = (j / PER) * Math.PI * 2;
      const c = Math.cos(a), s = Math.sin(a);
      pts.push([
        cx + r * (c * ux + s * vx),
        cy + r * (c * uy + s * vy),
        cz + r * (c * uz + s * vz),
      ]);
    }
  }
  return pts;
}

/* ── Human figure point cloud ─────────────────────────────── */
// Coordinate system: Y = up, total height ≈ 2.0 units (-1.0 → +1.0)

function buildFigure(): V3[] {
  return [
    // ── Head ──
    ...sphere(0, 0.83, 0, 0.155, 300),
    // ── Neck ──
    ...cylinder(0, 0.67, 0, 0, 0.68, 0, 0.048, 2),
    // ── Torso ──
    ...cylinder(0, 0.0, 0, 0, 0.64, 0, 0.175, 32),
    // ── Shoulder cross-bar ──
    ...cylinder(-0.23, 0.56, 0, 0.23, 0.56, 0, 0.055, 5),
    // ── Left upper arm ──
    ...cylinder(-0.23, 0.56, 0,  -0.34, 0.14, 0.06, 0.052, 14),
    // ── Left forearm ──
    ...cylinder(-0.34, 0.14, 0.06, -0.30, -0.30, 0.02, 0.042, 12),
    // ── Right upper arm ──
    ...cylinder( 0.23, 0.56, 0,   0.34, 0.14, 0.06, 0.052, 14),
    // ── Right forearm ──
    ...cylinder( 0.34, 0.14, 0.06,  0.30, -0.30, 0.02, 0.042, 12),
    // ── Hip bar ──
    ...cylinder(-0.18, 0.0, 0, 0.18, 0.0, 0, 0.09, 4),
    // ── Left thigh ──
    ...cylinder(-0.14, 0.0, 0, -0.17, -0.50, 0, 0.068, 16),
    // ── Left shin ──
    ...cylinder(-0.17, -0.50, 0, -0.15, -1.00, 0, 0.052, 14),
    // ── Right thigh ──
    ...cylinder( 0.14, 0.0, 0,  0.17, -0.50, 0, 0.068, 16),
    // ── Right shin ──
    ...cylinder( 0.17, -0.50, 0,  0.15, -1.00, 0, 0.052, 14),
  ];
}

/* ── Rotation matrices ────────────────────────────────────── */

function rotY(p: V3, a: number): V3 {
  const c = Math.cos(a), s = Math.sin(a);
  return [c * p[0] + s * p[2], p[1], -s * p[0] + c * p[2]];
}
function rotX(p: V3, a: number): V3 {
  const c = Math.cos(a), s = Math.sin(a);
  return [p[0], c * p[1] - s * p[2], s * p[1] + c * p[2]];
}

/* ── Gold colour ramp by depth ────────────────────────────── */
// depth t ∈ [0, 1] → dim gold … bright gold
function goldColor(t: number, alpha: number): string {
  const r = Math.round(74  + t * (212 - 74));
  const g = Math.round(61  + t * (184 - 61));
  const b = Math.round(26  + t * (74  - 26));
  return `rgba(${r},${g},${b},${alpha})`;
}

/* ── State colour tint  ───────────────────────────────────── */
function stateColor(state: PipelineState, t: number, alpha: number): string {
  if (state === "listening") {
    const r = Math.round(40  + t * (80  - 40));
    const g = Math.round(160 + t * (220 - 160));
    const b = Math.round(120 + t * (160 - 120));
    return `rgba(${r},${g},${b},${alpha})`;
  }
  if (state === "thinking") {
    const r = Math.round(60  + t * (120 - 60));
    const g = Math.round(100 + t * (160 - 100));
    const b = Math.round(180 + t * (240 - 180));
    return `rgba(${r},${g},${b},${alpha})`;
  }
  if (state === "speaking") {
    const r = Math.round(180 + t * (255 - 180));
    const g = Math.round(130 + t * (200 - 130));
    const b = Math.round(20  + t * (60  - 20));
    return `rgba(${r},${g},${b},${alpha})`;
  }
  return goldColor(t, alpha);
}

/* ── Component ───────────────────────────────────────────── */

export function AsciiPerson({
  state = "idle",
  width = 480,
  height = 620,
  className = "",
}: AsciiPersonProps) {
  const canvasRef  = useRef<HTMLCanvasElement>(null);
  const figureRef  = useRef<V3[]>([]);
  const mouseRef   = useRef({ x: 0.5, y: 0.5 }); // 0..1 normalised
  const rotRef     = useRef({ y: 0, x: 0 });       // current smoothed rotation
  const stateRef   = useRef<PipelineState>(state);
  const frameRef   = useRef<number>(0);
  const timeRef    = useRef(0);

  // Keep stateRef current without re-running effects
  stateRef.current = state;

  // Build figure once
  const getPoints = useCallback(() => {
    if (figureRef.current.length === 0) {
      figureRef.current = buildFigure();
    }
    return figureRef.current;
  }, []);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    // Track mouse position
    const onMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      // Normalise relative to the whole viewport for smoother tracking
      mouseRef.current = {
        x: e.clientX / window.innerWidth,
        y: e.clientY / window.innerHeight,
      };
    };
    window.addEventListener("mousemove", onMove);

    // Char cell dimensions (Space Mono 9px ≈ 5.4 wide × 9 tall)
    const FONT_SIZE = 9;
    const CW = 5.4;
    const CH = 9;
    const COLS = Math.floor(width  / CW);
    const ROWS = Math.floor(height / CH);

    ctx.font = `${FONT_SIZE}px "Space Mono", monospace`;

    const points = getPoints();

    let last = performance.now();

    function frame(now: number) {
      const dt = Math.min((now - last) / 1000, 0.05);
      last = now;
      timeRef.current += dt;
      const t = timeRef.current;

      const st = stateRef.current;

      // ── Target rotation from mouse + state ──
      const targetY = (mouseRef.current.x - 0.5) * 1.2;   // ±0.6 rad
      const targetX = (mouseRef.current.y - 0.5) * -0.3;  // ±0.15 rad

      // Extra animation per state
      let extraY = 0, extraX = 0, breatheY = 0;
      if (st === "idle") {
        extraY    = Math.sin(t * 0.4) * 0.08;  // gentle idle sway
        breatheY  = Math.sin(t * 1.2) * 0.012; // breathing
      } else if (st === "listening") {
        extraX    = -0.08;                       // lean forward
        breatheY  = Math.sin(t * 2.0) * 0.018;
      } else if (st === "thinking") {
        extraY    = Math.sin(t * 0.9) * 0.18;   // pensive rotation
      } else if (st === "speaking") {
        extraY    = Math.sin(t * 2.2) * 0.06;   // slight animation
        breatheY  = Math.sin(t * 3.0) * 0.025;
      }

      // Smooth interpolation
      rotRef.current.y += ((targetY + extraY) - rotRef.current.y) * 0.06;
      rotRef.current.x += ((targetX + extraX) - rotRef.current.x) * 0.06;

      const ry = rotRef.current.y;
      const rx = rotRef.current.x;

      // ── Clear ──
      ctx!.clearRect(0, 0, width, height);

      // ── Project + depth-sort ──
      type Proj = { col: number; row: number; depth: number };
      const projected: Proj[] = [];
      // Grid to track closest point per cell
      const grid = new Map<number, number>(); // key=col*ROWS+row → depth

      // Projection scale: figure is ~2 units tall, we want it to fill ~80% of canvas height
      const scale  = (height * 0.42);
      const fov    = 3.2;
      const cx     = width  / 2;
      const cy     = height / 2 - height * 0.04; // slightly above center

      for (const p of points) {
        // Apply breathing to Y
        const bp: V3 = [p[0], p[1] + breatheY, p[2]];

        // Rotate
        let r = rotY(bp, ry);
        r     = rotX(r,  rx);

        // Perspective project
        const depth = r[2] + fov;
        if (depth <= 0) continue;
        const sx = cx + (r[0] / depth) * fov * scale;
        const sy = cy - (r[1] / depth) * fov * scale;

        const col = Math.floor(sx / CW);
        const row = Math.floor(sy / CH);
        if (col < 0 || col >= COLS || row < 0 || row >= ROWS) continue;

        const key = col * ROWS + row;
        const prev = grid.get(key);
        if (prev === undefined || r[2] > prev) {
          grid.set(key, r[2]);
          projected.push({ col, row, depth: r[2] });
        }
      }

      // Find depth range for colour mapping
      let minZ = Infinity, maxZ = -Infinity;
      for (const p of projected) {
        if (p.depth < minZ) minZ = p.depth;
        if (p.depth > maxZ) maxZ = p.depth;
      }
      const dZ = maxZ - minZ || 1;

      // Draw characters back-to-front
      projected.sort((a, b) => a.depth - b.depth);
      for (const p of projected) {
        const tDepth = (p.depth - minZ) / dZ; // 0=back 1=front
        const alpha  = 0.25 + tDepth * 0.75;
        ctx!.fillStyle = stateColor(st, tDepth, alpha);
        ctx!.fillText("#", p.col * CW, (p.row + 1) * CH);
      }

      frameRef.current = requestAnimationFrame(frame);
    }

    frameRef.current = requestAnimationFrame(frame);

    return () => {
      cancelAnimationFrame(frameRef.current);
      window.removeEventListener("mousemove", onMove);
    };
  }, [width, height, getPoints]);

  return (
    <canvas
      ref={canvasRef}
      width={width}
      height={height}
      className={className}
      style={{ display: "block", cursor: "crosshair" }}
      aria-hidden="true"
    />
  );
}
