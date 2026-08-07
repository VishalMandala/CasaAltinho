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
