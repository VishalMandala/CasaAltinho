/**
 * Adaptive quality tiers and capability detection (brief §19, §20, §23).
 *
 * The target device is a phone in a sales office, so this is not academic: a tier
 * that renders at 12 fps loses the sale more surely than one that renders fewer
 * palms. Detection is deliberately conservative — when a signal is ambiguous the
 * lower tier wins, because a smooth medium beats a stuttering high.
 */

export type QualityTier = "high" | "medium" | "low";

export interface QualitySettings {
  tier: QualityTier;
  /** Device-pixel-ratio clamp passed to the Canvas. */
  dpr: [number, number];
  shadows: boolean;
  shadowMapSize: number;
  /** Show the ~194 palm instances. */
  vegetation: boolean;
  /** Load furniture models when a villa is selected. */
  furniture: boolean;
  /** Image-based lighting from the HDRI. */
  environment: boolean;
  antialias: boolean;
}

export const QUALITY: Record<QualityTier, QualitySettings> = {
  high: {
    tier: "high",
    dpr: [1, 2],
    shadows: true,
    shadowMapSize: 2048,
    vegetation: true,
    furniture: true,
    environment: true,
    antialias: true,
  },
  medium: {
    tier: "medium",
    dpr: [1, 1.5],
    shadows: true,
    shadowMapSize: 1024,
    vegetation: true,
    furniture: true,
    environment: true,
    antialias: true,
  },
  low: {
    tier: "low",
    // Shadows are the single most expensive thing in this scene: one directional
    // light covering a 360 m site means a large ortho frustum and a full extra
    // depth pass. Dropping them is worth more than any geometry reduction here.
    dpr: [1, 1],
    shadows: false,
    shadowMapSize: 512,
    vegetation: true,
    furniture: true,
    environment: false,
    antialias: false,
  },
};

/** True when the browser can actually give us a WebGL context (brief §19). */
export function hasWebGL(): boolean {
  if (typeof window === "undefined") return true; // don't block SSR
  try {
    const c = document.createElement("canvas");
    return !!(
      c.getContext("webgl2") ||
      c.getContext("webgl") ||
      c.getContext("experimental-webgl")
    );
  } catch {
    return false;
  }
}

/** Honour the OS "reduce motion" setting (brief §20). */
export function prefersReducedMotion(): boolean {
  if (typeof window === "undefined") return false;
  return window.matchMedia?.("(prefers-reduced-motion: reduce)").matches ?? false;
}

/**
 * Pick a starting tier from what the device tells us up front.
 *
 * These are hints, not measurements — deviceMemory and hardwareConcurrency are
 * absent or deliberately coarsened in several browsers, and a high core count says
 * nothing about the GPU. So this only sets the STARTING tier; PerformanceMonitor
 * corrects it from real frame times once the scene is running.
 */
export function detectTier(): QualityTier {
  if (typeof window === "undefined") return "high";

  const nav = navigator as Navigator & {
    deviceMemory?: number;
    hardwareConcurrency?: number;
  };

  // Coarse pointer + narrow viewport is the strongest signal we get for "phone".
  const coarse = window.matchMedia?.("(pointer: coarse)").matches ?? false;
  const narrow = Math.min(window.innerWidth, window.innerHeight) < 700;
  if (coarse && narrow) return "low";

  const mem = nav.deviceMemory ?? 8;
  const cores = nav.hardwareConcurrency ?? 8;
  if (mem <= 4 || cores <= 4) return "low";
  if (mem <= 8 || cores <= 8 || coarse) return "medium";

  return "high";
}

export function settingsFor(tier: QualityTier): QualitySettings {
  return QUALITY[tier];
}
