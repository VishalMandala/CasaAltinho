import type { LightingKey } from "@/lib/store";

/**
 * Lighting presets transcribed from design-reference.json -> lighting_setups,
 * which the render analysis solved from measurable shadow evidence in the
 * November 2022 render package.
 *
 * Where the reference states a limit, it is honoured rather than invented:
 * DAY_AERIAL_NOON explicitly records that true compass azimuth is NOT determinable
 * from the aerial frame (no sky, no horizon, no known-orientation object), so the
 * sun direction here is camera-relative, matching how the reference describes it.
 *
 * GOLDEN_HOUR is flagged in the reference as AUTHORED, NOT REFERENCED — no render
 * supports it. It is offered as a design proposal and labelled as such in the UI.
 */
export interface LightingPreset {
  key: LightingKey;
  label: string;
  /** true when the reference derived this from actual renders */
  grounded: boolean;
  referenceName: string;
  sunPosition: [number, number, number];
  sunColor: string;
  sunIntensity: number;
  skyTop: string;
  skyBottom: string;
  hemiIntensity: number;
  background: string;
  fogColor: string;
  fogDensity: number;
  exposure: number;
  /** drei <Sky> tuning; null means render a flat gradient background instead */
  sky: { turbidity: number; rayleigh: number } | null;
  note: string;
}

export const LIGHTING: Record<LightingKey, LightingPreset> = {
  day: {
    key: "day",
    label: "Day",
    grounded: true,
    referenceName: "DAY_GROUND_MIDMORNING",
    // reference: 55-65 deg elevation, key upper-left and slightly behind camera
    sunPosition: [-90, 150, 70],
    sunColor: "#FFF3E2", // 5400-5800 K neutral-warm
    sunIntensity: 2.1,
    skyTop: "#8FB4D9",
    skyBottom: "#DBE6EE",
    hemiIntensity: 0.55,
    background: "#DBE6EE",
    fogColor: "#D8E2E6",
    fogDensity: 0.0016,
    exposure: 1.15,
    sky: { turbidity: 6, rayleigh: 1.2 },
    note: "Bright, lifted-black, low contrast with a near-blown sky. Shaded render planes swing cool to #A7B2B8.",
  },
  goldenHour: {
    key: "goldenHour",
    label: "Golden hour",
    grounded: false,
    referenceName: "GOLDEN_HOUR_INTERSTITIAL",
    sunPosition: [-150, 26, 40], // ~8 deg elevation, proposed
    sunColor: "#FFC98A", // 3200 K
    sunIntensity: 2.4,
    skyTop: "#6E93B8",
    skyBottom: "#F0C9A0",
    hemiIntensity: 0.5,
    background: "#EBD3B4",
    fogColor: "#E8C9A6",
    fogDensity: 0.0021,
    exposure: 1.1,
    sky: { turbidity: 9, rayleigh: 2.4 },
    note: "AUTHORED, NOT REFERENCED. No render in the set supports golden hour — day frames solve to 40-75 deg and dusk to -2 to -8 deg, with nothing between. Design proposal requiring sign-off.",
  },
  dusk: {
    key: "dusk",
    label: "Dusk",
    grounded: true,
    referenceName: "DUSK_BLUEHOUR_GROUND",
    sunPosition: [-120, -8, 30], // below horizon; no direct sun term
    sunColor: "#5E7A96",
    sunIntensity: 0.35,
    skyTop: "#282C34",
    skyBottom: "#4B6684",
    hemiIntensity: 0.75,
    background: "#41597A",
    fogColor: "#3C536F",
    fogDensity: 0.0026,
    exposure: 1.25,
    sky: null,
    note: "Civil twilight, 15-30 min after sunset. Three bands must stay separate: cool ambient 8000-12000 K, warm interior practicals 2500-2800 K, landscape uplights warmer still at 2200-2500 K.",
  },
  night: {
    key: "night",
    label: "Night",
    grounded: true,
    referenceName: "NIGHT_AERIAL_BLUEHOUR",
    sunPosition: [-60, -30, 20],
    sunColor: "#2A3A52",
    sunIntensity: 0.12,
    skyTop: "#0B1220",
    skyBottom: "#243247",
    hemiIntensity: 0.5,
    background: "#16202E",
    fogColor: "#16202E",
    fogDensity: 0.0032,
    exposure: 1.35,
    sky: null,
    note: "Deliberate two-temperature scheme and it IS the composition: interiors and street lamps warm 2700-3000 K, ambient sky dome and pool light cool 7000-9000 K. Keep the bands separate or the frame reads 'dark' rather than 'evening'.",
  },
};

export const LIGHTING_ORDER: LightingKey[] = ["day", "goldenHour", "dusk", "night"];
