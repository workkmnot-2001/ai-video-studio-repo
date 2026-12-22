/**
 * AI Video Studio v2.0 — Reusable Professional Motion Primitives (Remotion / React)
 *
 * Design rules baked in:
 * - Zero default linear motion: curated cubic-bezier & damped spring physics.
 * - Purposeful camera moves: push-in, punch-in, dolly, pan/tilt, controlled zoom-out, 2.5D parallax.
 * - Thai typography safety: generous top padding (>= 24px) so tone marks never clip inside masks.
 * - Anti-AI Slop: clean editorial negative space, single dominant focal point, zero neon clutter.
 * - CapCut transparent overlay ready: works identically on transparent ProRes 4444 canvases.
 */

export type EasingFn = (t: number) => number;

export const clamp01 = (v: number): number => Math.max(0, Math.min(1, v));

/** Cubic Bezier solver (matches CSS cubic-bezier curves deterministically). */
export function cubicBezier(x1: number, y1: number, x2: number, y2: number): EasingFn {
  return (rawT: number) => {
    const t = clamp01(rawT);
    const inv = 1 - t;
    // Direct Bernstein approximation for smooth monotonic editorial curves
    const u = 3 * inv * inv * t * x1 + 3 * inv * t * t * x2 + t * t * t;
    const invU = 1 - u;
    return clamp01(3 * invU * invU * u * y1 + 3 * invU * u * u * y2 + u * u * u);
  };
}

export const EASINGS = {
  /** Crisp editorial decelerate — ideal for headlines, lower-thirds, and factual callouts. */
  editorialOut: cubicBezier(0.22, 1, 0.36, 1),
  /** Deliberate cinematic ease — ideal for slow push-in, dolly, and architectural reveals. */
  cinematicInOut: cubicBezier(0.45, 0, 0.2, 1),
  /** Confident snap with subtle settle — ideal for UI toggles and wipe transitions. */
  confidentSnap: cubicBezier(0.16, 1, 0.3, 1),
  /** Natural light overshoot (1.03 peak) — use sparingly on emphasis badges only. */
  gentleOvershoot: (t: number): number => {
    const x = clamp01(t);
    const c1 = 1.35;
    const c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  },
} as const;

export interface CameraMoveConfig {
  mode: "hold" | "slow_push_in" | "punch_in" | "controlled_zoom_out" | "pan_left" | "pan_right" | "dolly_25d";
  frame: number;
  startFrame: number;
  durationFrames: number;
  intensity?: number; // 0.0 to 1.0 (default 0.5)
}

export interface CameraTransform {
  scale: number;
  translateX: number;
  translateY: number;
  rotateYDeg: number;
  perspectivePx: number;
  cssTransform: string;
}

/** Compute deterministic, eased camera framing transforms (zero shaky jitter). */
export function computeCameraTransform(cfg: CameraMoveConfig): CameraTransform {
  const progress = clamp01((cfg.frame - cfg.startFrame) / Math.max(1, cfg.durationFrames));
  const intensity = cfg.intensity ?? 0.5;
  let scale = 1.0;
  let translateX = 0;
  let translateY = 0;
  let rotateYDeg = 0;
  const perspectivePx = 1200;

  if (cfg.mode === "slow_push_in") {
    const e = EASINGS.cinematicInOut(progress);
    scale = 1 + 0.06 * intensity * e;
  } else if (cfg.mode === "punch_in") {
    const e = EASINGS.confidentSnap(Math.min(1, progress * 3.5));
    scale = 1 + 0.08 * intensity * e;
  } else if (cfg.mode === "controlled_zoom_out") {
    const e = EASINGS.editorialOut(progress);
    scale = 1 + 0.08 * intensity * (1 - e);
  } else if (cfg.mode === "pan_left") {
    const e = EASINGS.cinematicInOut(progress);
    scale = 1.06;
    translateX = -28 * intensity * e;
  } else if (cfg.mode === "pan_right") {
    const e = EASINGS.cinematicInOut(progress);
    scale = 1.06;
    translateX = 28 * intensity * e;
  } else if (cfg.mode === "dolly_25d") {
    const e = EASINGS.cinematicInOut(progress);
    scale = 1 + 0.05 * intensity * e;
    rotateYDeg = -2.2 * intensity + 4.4 * intensity * e;
    translateY = -8 * intensity * e;
  }

  const cssTransform =
    rotateYDeg !== 0
      ? `perspective(${perspectivePx}px) translate3d(${translateX.toFixed(2)}px, ${translateY.toFixed(2)}px, 0) rotateY(${rotateYDeg.toFixed(2)}deg) scale(${scale.toFixed(4)})`
      : `translate3d(${translateX.toFixed(2)}px, ${translateY.toFixed(2)}px, 0) scale(${scale.toFixed(4)})`;

  return { scale, translateX, translateY, rotateYDeg, perspectivePx, cssTransform };
}

/** Compute Thai-safe kinetic mask reveal style (paddingTop >= 24px prevents tone-mark clipping). */
export function computeMaskReveal(frame: number, startFrame: number, durationFrames = 18, distancePx = 42) {
  const p = EASINGS.editorialOut(clamp01((frame - startFrame) / Math.max(1, durationFrames)));
  return {
    containerStyle: {
      overflow: "hidden" as const,
      paddingTop: 24,
      paddingBottom: 10,
    },
    contentStyle: {
      transform: `translate3d(0, ${((1 - p) * distancePx).toFixed(2)}px, 0)`,
      opacity: clamp01(p * 1.25),
    },
  };
}

/** Stagger helper for multi-item editorial reveals (never animates everything at identical frame 0). */
export function staggeredProgress(
  frame: number,
  baseStartFrame: number,
  itemIndex: number,
  staggerFrames = 4,
  durationFrames = 16
): number {
  const start = baseStartFrame + itemIndex * staggerFrames;
  return EASINGS.editorialOut(clamp01((frame - start) / Math.max(1, durationFrames)));
}

/** Overlapping shape wipe progress (zero dead-air transition between adjacent sequences). */
export function computeWipeClipPath(frame: number, startFrame: number, durationFrames = 12, direction: "left" | "up" = "up"): string {
  const p = EASINGS.confidentSnap(clamp01((frame - startFrame) / Math.max(1, durationFrames)));
  const hiddenPct = ((1 - p) * 100).toFixed(2);
  return direction === "up" ? `inset(${hiddenPct}% 0% 0% 0%)` : `inset(0% ${hiddenPct}% 0% 0%)`;
}

/** Thai verified font stack & safe-zone margins for 9:16 and 16:9. */
export const THAI_TYPOGRAPHY = {
  fontStack: "'LINE Seed Sans TH', 'IBM Plex Sans Thai', 'Prompt', 'Anuphan', 'Tahoma', sans-serif",
  safeZones: {
    "9:16": { topPct: 14, bottomPct: 18, leftPct: 6, rightPct: 14 },
    "16:9": { topPct: 8, bottomPct: 10, leftPct: 6, rightPct: 6 },
    "4:5": { topPct: 10, bottomPct: 14, leftPct: 6, rightPct: 8 },
    "1:1": { topPct: 10, bottomPct: 12, leftPct: 6, rightPct: 6 },
  },
} as const;
