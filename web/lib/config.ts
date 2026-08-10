/**
 * Centralised scene configuration (brief §22).
 *
 * Everything that tunes how the experience looks or performs lives here, so the
 * visual can be adjusted without touching component logic. Values that are DERIVED
 * from the project's own measured data — the site centre, the storey height, the
 * villa palette — carry a note saying where they came from, because changing them
 * silently desynchronises the web scene from the Blender renders and the CAD.
 */

/* ---- camera ------------------------------------------------------------- */

export const CAMERA = {
  /** Opening master-plan framing. Chosen to hold all five terraces in frame. */
  initial: { position: [150, 135, 175] as const, fov: 38, near: 0.5, far: 3000 },
  /** OrbitControls target — the site centroid from stage 2 massing. */
  target: [95, 38, -125] as const,
  minDistance: 18,
  maxDistance: 620,
  /** Stop just above the horizon so the camera never goes under the terrain. */
  maxPolarAngle: Math.PI / 2.15,
  damping: 0.08,
  /** Villa-selected framing: how far back and how high, in metres. */
  villa: { distance: 46, height: 26 },
} as const;

/* ---- architecture ------------------------------------------------------- */

/**
 * Storey height, metres. Decoded from the fabric mesh and cross-checked against
 * placement.json's floor datums for B1 (44.68 / 47.83 / 50.98 / 54.13).
 * The Blender plate renderer uses the same constant — they must not drift.
 */
export const FLOOR_HEIGHT = 3.15;
export const WALL_HEIGHT = 2.85;
export const SLAB_THICKNESS = 0.18;

/* ---- palette ------------------------------------------------------------ */

/**
 * De-lit authored albedo sampled from the client's approved November 2022 renders
 * (stage 14 exterior, stage 21 interior). Sampling real pixels means the web scene
 * matches the signed-off look by construction rather than by eye.
 *
 * Note there is no teal here. The exterior pool mosaic is turquoise, but the
 * interior accent throughout the approved renders is rust/terracotta against cream.
 */
export const PALETTE = {
  wall: "#EDE7DC",
  ceiling: "#F4F2ED",
  floorMarble: "#B4ADA4",
  joineryWalnut: "#55402E",
  leatherRust: "#9E4E22",
  upholsteryLinen: "#DCD3C4",
  drapeTaupe: "#B7A98F",
  frameCharcoal: "#2A2622",
  stoneSplitface: "#897E6B",
  timberLouvre: "#6B6764",
  jaliScreen: "#5D6E71",
  poolMosaic: "#9EC2C9",
  foliage: "#647B55",
} as const;

/* ---- UI ----------------------------------------------------------------- */

export const UI = {
  /** Panel breakpoint. Below this the side panels become bottom sheets. */
  mobileMaxWidth: 768,
  /** Framer/CSS transition used across panels, seconds. */
  transition: 0.35,
} as const;

/* ---- assets ------------------------------------------------------------- */

export const ASSETS = {
  site: "/models/full.draco.glb",
  interiors: "/models/interiors.draco.glb",
  furnitureDir: "/models/furniture",
  dracoDecoder: "/draco/",
  hdri: "/hdri/sky_clear_1k.hdr",
  placement: "/data/furniture-placement.json",
} as const;

/**
 * Image-based lighting strength.
 *
 * Deliberately low. The four lighting presets already balance a hemisphere and a sun
 * per mood; an environment map at the default 1.0 stacks another full ambient term on
 * top and blows the villas to white. What the HDRI is worth here is specular response
 * and directional colour, not illumination.
 */
export const ENV_INTENSITY = 0.25;
