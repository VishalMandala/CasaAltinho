import type { PalmData } from "@/components/Palms";
import type {
  DesignReference,
  Massing,
  RowLetter,
  Terraced,
  UnitSchedule,
  Villa,
  VillaType,
  VillaTypes,
  PlanManifest,
  PlanManifestEntry,
  PlanImage,
} from "@/types/casa";

const ROWS: RowLetter[] = ["A", "B", "C", "D", "E"];

function isRow(v: string): v is RowLetter {
  return (ROWS as string[]).includes(v);
}

/**
 * Merge the unit schedule with the massing model into the Villa shape the UI uses.
 * Schedule is authoritative for identity and SBUA; massing is authoritative for
 * geometry (position, base elevation, footprint, height).
 */
export function mergeVillas(schedule: UnitSchedule, massing: Massing): Villa[] {
  const byId = new Map(massing.villas.map((v) => [v.unit_id, v]));
  const out: Villa[] = [];

  for (const u of schedule.units) {
    const m = byId.get(u.unit_id);
    if (!m) continue; // schedule entry with no geometry — skip rather than fake it
    const row = u.unit_id[0];
    if (!isRow(row)) continue;
    const index = Number.parseInt(u.unit_id.slice(1), 10);
    out.push({
      id: u.unit_id,
      row,
      index: Number.isFinite(index) ? index : 0,
      x: m.x_m,
      y: m.y_m,
      baseZ: m.terrain_z_m,
      footprint: m.footprint_m,
      height: m.height_m,
      storeys: m.storeys,
      sbua: u.sbua_sqm,
      sbuaKnown: u.sbua_sqm !== null,
      position: [m.x_m, m.terrain_z_m, -m.y_m],
    });
  }

  out.sort((a, b) => (a.row === b.row ? a.index - b.index : a.row.localeCompare(b.row)));
  return out;
}

export interface CasaData {
  schedule: UnitSchedule;
  massing: Massing;
  terraced: Terraced;
  design: DesignReference;
  palms: PalmData;
  villaTypes: VillaTypes;
  plans: PlanManifest;
  villas: Villa[];
}

async function getJson<T>(path: string): Promise<T> {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`failed to load ${path}: ${res.status}`);
  return (await res.json()) as T;
}

export async function loadCasaData(): Promise<CasaData> {
  const [schedule, massing, terraced, design, palms, villaTypes, plans] = await Promise.all([
    getJson<UnitSchedule>("/data/unit-schedule.json"),
    getJson<Massing>("/data/massing.json"),
    getJson<Terraced>("/data/terraced.json"),
    getJson<DesignReference>("/data/design-reference.json"),
    getJson<PalmData>("/data/palms.json"),
    getJson<VillaTypes>("/data/villa-types.json"),
    getJson<PlanManifest>("/plans/manifest.json"),
  ]);
  return {
    schedule, massing, terraced, design, palms, villaTypes, plans,
    villas: mergeVillas(schedule, massing),
  };
}

/** Site centre in three.js space, for framing the default camera. */
export function siteCentre(massing: Massing): [number, number, number] {
  const [w, h] = massing.site_extent_m;
  const midZ = (massing.terrain.z_min + massing.terrain.z_max) / 2;
  return [w / 2, midZ, -h / 2];
}

/** Group villas by terrace row, ordered north (high) to south (low). */
export function villasByRow(villas: Villa[]): { row: RowLetter; villas: Villa[] }[] {
  const map = new Map<RowLetter, Villa[]>();
  for (const v of villas) {
    const arr = map.get(v.row) ?? [];
    arr.push(v);
    map.set(v.row, arr);
  }
  return ROWS.filter((r) => map.has(r)).map((row) => ({
    row,
    villas: (map.get(row) ?? []).sort((a, b) => a.index - b.index),
  }));
}

export function parseHexColor(hex: string, fallback = "#cccccc"): string {
  const h = hex?.trim();
  return /^#?[0-9a-fA-F]{6}$/.test(h ?? "") ? (h.startsWith("#") ? h : `#${h}`) : fallback;
}

/** The type a given unit belongs to, or null if unmapped. */
export function typeForUnit(types: VillaTypes, unitId: string | null): VillaType | null {
  if (!unitId) return null;
  return types.types.find((t) => t.applies_to.includes(unitId)) ?? null;
}

/** Plan image for a type/floor, or null when none was produced. */
export function planImage(
  plans: PlanManifest,
  typeId: string,
  floorKey: string,
): PlanImage | null {
  const entry = plans[typeId];
  if (!entry || typeof entry === "string") return null;
  return (entry as PlanManifestEntry).floors.find((f) => f.floor_key === floorKey) ?? null;
}
