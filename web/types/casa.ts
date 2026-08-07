/** Shared domain types. Shapes mirror the Stage 0-5 JSON deliverables exactly. */

export type RowLetter = "A" | "B" | "C" | "D" | "E";

/** One entry of unit-schedule.json -> units[] */
export interface ScheduleUnit {
  unit_id: string;
  type_letter: string;
  labels: number;
  x_m: number;
  y_m: number;
  sbua_sqm: number | null;
  sbua_source: string;
}

export interface UnitSchedule {
  project: string;
  rera: string;
  derived: string;
  source: string;
  method: string;
  total_units: number;
  by_type: Record<string, number>;
  future_villa_labels?: number;
  units: ScheduleUnit[];
  type_notes: Record<string, string>;
  caveats: string[];
  layout?: {
    organisation: string;
    rows: { row: string; units: string[]; count: number }[];
    row_count: number;
    verified: string;
    fall_direction: string;
    access: string;
  };
  built_extent_m?: { x: number; y: number; note: string };
}

/** One entry of massing.json -> villas[] */
export interface MassingVilla {
  unit_id: string;
  x_m: number;
  y_m: number;
  terrain_z_m: number;
  footprint_m: [number, number];
  floor_area_sqm: number;
  height_m: number;
  storeys: number;
  footprint_source: string;
}

export interface Massing {
  project: string;
  stage: string;
  layout_revision: string;
  units: string;
  up_axis: string;
  north: string;
  origin_world_cad: [number, number];
  site_extent_m: [number, number];
  terrain: {
    cad_spot_levels_used: number;
    z_min: number;
    z_max: number;
    fall_m: number;
    mesh_vertices: number;
    mesh_faces: number;
  };
  massing: {
    storeys: number;
    floor_to_floor_m: number;
    total_height_m: number;
    aspect_ratio: number;
  };
  villas: MassingVilla[];
}

/** terraced.json */
export interface Terraced {
  stage: string;
  why: string;
  rows: Record<string, { platform_z_m: number; units: number }>;
  risers_m: Record<string, number>;
  platform_half_depth_m: number;
  terrain: { grid_m: number; vertices: number; faces: number };
  retaining_walls: { index: number; length_m: number; height_m: number; from: string }[];
  vegetation_count: number;
  caveats: string[];
}

/** design-reference.json (subset actually consumed by the runtime) */
export interface DesignMaterial {
  name: string;
  applies_to: string;
  base_color_hex: string;
  roughness: string;
  metalness: string;
  authoring_notes: string;
}

export interface LightingSetup {
  name: string;
  sun_elevation: string;
  sun_azimuth: string;
  colour_temp: string;
  notes: string;
}

export interface CameraShot {
  chapter: string;
  shot_name: string;
  height_m: string;
  pitch: string;
  movement: string;
  duration_s: string;
  notes: string;
}

export interface DesignReference {
  material_library: DesignMaterial[];
  lighting_setups: LightingSetup[];
  camera_shot_list: CameraShot[];
  brand: { palette: string[]; typography_notes: string };
  performance_strategy: string[];
  contradictions?: string[];
}

/** A villa merged from schedule + massing, which is what the UI actually uses. */
export interface Villa {
  id: string;
  row: RowLetter;
  index: number;
  /** metres, model space (X east, Z north-negative) */
  x: number;
  y: number;
  baseZ: number;
  footprint: [number, number];
  height: number;
  storeys: number;
  sbua: number | null;
  sbuaKnown: boolean;
  /** three.js position: [x, baseZ, -y] */
  position: [number, number, number];
}

export type ViewMode = "masterplan" | "villa" | "tour";

/* ---- villa type model (Phase 4) ---------------------------------------- */

export interface TypeRoom {
  name: string;
  w_m: number;
  h_m: number;
  area_sqm: number;
}

export type FloorCoverage = "good" | "partial" | "sparse" | "none";

export interface TypeFloor {
  key: string;
  label: string;
  area_sqm: number | null;
  area_source: string;
  rooms: TypeRoom[];
  room_count: number;
  room_sum_sqm: number;
  room_sum_pct_of_floor: number | null;
  /** which source the rooms came from, per floor */
  rooms_source: "cad" | "brochure" | "brochure-transcribed" | null;
  coverage: FloorCoverage;
}

export interface VillaType {
  id: string;
  label: string;
  applies_to: string[];
  unit_count: number;
  sbua_sqm: number | null;
  sbua_source: string;
  storeys: number;
  floor_to_floor_m: number;
  height_m: number;
  floors: TypeFloor[];
  has_room_data: boolean;
  /** present when a schedule was read from a raster plan rather than parsed */
  transcription_note?: string;
}

export interface VillaTypes {
  project: string;
  derived: string;
  sources: { cad: string; brochure: string };
  types: VillaType[];
  validation: {
    units_mapped: number;
    units_total: number;
    every_unit_mapped_once: boolean;
    types_without_room_data: string[];
    note_A1: string;
  };
}

/* ---- floor plan images (Phase 3) --------------------------------------- */

export interface PlanImage {
  floor_key: string;
  label: string;
  image: string;
  w: number;
  h: number;
  bytes: number;
}

export interface PlanManifestEntry {
  page: number;
  split_method: string;
  floors: PlanImage[];
}

/** keyed by villa type id; `_note` carries the provenance caveat */
export type PlanManifest = Record<string, PlanManifestEntry | string>;

/* ---- furniture library + placement (Phase 7) --------------------------- */

/**
 * One placed piece, in the same world frame as `interiors.draco.glb`.
 *
 * `inferred` is true when the CAD block was anonymous (names like "tytyt") and the
 * model was chosen from the block's footprint plus the floor's room composition,
 * rather than read from a labelled category. Roughly 40% of placements are inferred;
 * the flag is carried through so the UI can distinguish documented from deduced.
 */
export interface FurniturePlacement {
  unit: string;
  type: string;
  floor: string;
  floor_index: number;
  model: string;
  x: number;
  y: number;
  z: number;
  rot_y: number;
  inferred: boolean;
  floor_character: "bedroom" | "living" | "service" | "unknown";
  cad_category: string;
  cad_footprint_m: [number, number];
}

export interface FurnitureManifest {
  frame: string;
  method: string;
  models: Record<string, { footprint_m: [number, number] }>;
  counts: { placements: number; villas: number; inferred: number };
  placements: FurniturePlacement[];
}
