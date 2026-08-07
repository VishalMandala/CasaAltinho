/**
 * Data integrity tests.
 *
 * These assert against the shipped JSON, not against mocks. Every number here was
 * derived from the architect's CAD and independently cross-checked during Stages
 * 0-5, so a failure means either the data regenerated differently or a pipeline
 * change silently altered the twin. That is exactly the class of error this project
 * kept hitting, so it is what the tests guard.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { mergeVillas, villasByRow } from "@/lib/data";
import type { Massing, Terraced, UnitSchedule, DesignReference } from "@/types/casa";

const PUB = join(__dirname, "..", "public", "data");
const read = <T>(f: string): T => JSON.parse(readFileSync(join(PUB, f), "utf8")) as T;

const schedule = read<UnitSchedule>("unit-schedule.json");
const massing = read<Massing>("massing.json");
const terraced = read<Terraced>("terraced.json");
const design = read<DesignReference>("design-reference.json");
const palms = read<{ count: number; palms: { confidence: string }[] }>("palms.json");

describe("unit schedule", () => {
  it("has exactly 19 villas", () => {
    expect(schedule.total_units).toBe(19);
    expect(schedule.units).toHaveLength(19);
  });

  it("matches the A3/B4/C4/D5/E3 terrace distribution", () => {
    expect(schedule.by_type).toEqual({ A: 3, B: 4, C: 4, D: 5, E: 3 });
  });

  it("carries every expected unit id exactly once", () => {
    const expected = [
      "A1", "A2", "A3",
      "B1", "B2", "B3", "B4",
      "C1", "C2", "C3", "C4",
      "D1", "D2", "D3", "D4", "D5",
      "E1", "E2", "E3",
    ];
    const ids = schedule.units.map((u) => u.unit_id).sort();
    expect(ids).toEqual([...expected].sort());
    expect(new Set(ids).size).toBe(19);
  });

  it("is built on the current layout revision, not the superseded 2022 one", () => {
    expect(massing.layout_revision).toMatch(/REVISED SITE PLAN/i);
    expect(massing.layout_revision).toMatch(/04-11-23/);
  });
});

describe("SBUA — brochure-verified figures", () => {
  const sbua = (id: string) => schedule.units.find((u) => u.unit_id === id)?.sbua_sqm;

  it("matches the brochure for every known type", () => {
    expect(sbua("A1")).toBeCloseTo(417.99, 2);
    expect(sbua("B1")).toBeCloseTo(400.55, 2);
    expect(sbua("E1")).toBeCloseTo(631.64, 2);
    for (const id of ["A2", "A3", "C1", "C2", "C3", "C4", "E2", "E3"]) {
      expect(sbua(id)).toBeCloseTo(467.97, 2);
    }
  });

  it("leaves the B2-B4 / D1-D5 shared type null rather than inventing a figure", () => {
    for (const id of ["B2", "B3", "B4", "D1", "D2", "D3", "D4", "D5"]) {
      expect(sbua(id)).toBeNull();
    }
  });

  it("knows SBUA for exactly 11 of 19 units", () => {
    expect(schedule.units.filter((u) => u.sbua_sqm !== null)).toHaveLength(11);
  });
});

describe("terracing", () => {
  it("steps monotonically downhill A -> E", () => {
    const z = ["A", "B", "C", "D", "E"].map((r) => terraced.rows[r].platform_z_m);
    for (let i = 1; i < z.length; i++) expect(z[i]).toBeLessThan(z[i - 1]);
  });

  it("holds the measured platform elevations", () => {
    expect(terraced.rows.A.platform_z_m).toBeCloseTo(49.0, 2);
    expect(terraced.rows.B.platform_z_m).toBeCloseTo(45.5, 2);
    expect(terraced.rows.C.platform_z_m).toBeCloseTo(39.72, 2);
    expect(terraced.rows.D.platform_z_m).toBeCloseTo(32.92, 2);
    expect(terraced.rows.E.platform_z_m).toBeCloseTo(28.23, 2);
  });

  it("has risers that sum to the A-to-E fall", () => {
    const sum = Object.values(terraced.risers_m).reduce((a, b) => a + b, 0);
    const fall = terraced.rows.A.platform_z_m - terraced.rows.E.platform_z_m;
    expect(sum).toBeCloseTo(fall, 2);
  });

  it("gives every retaining wall a height from a real riser, not the old 1.8 m placeholder", () => {
    const risers = Object.values(terraced.risers_m).map((v) => Math.abs(v));
    const fromRiser = terraced.retaining_walls.filter((w) =>
      risers.some((r) => Math.abs(r - w.height_m) < 0.01),
    );
    expect(fromRiser.length).toBeGreaterThanOrEqual(terraced.retaining_walls.length - 1);
    expect(terraced.retaining_walls.every((w) => w.height_m !== 1.8)).toBe(true);
  });
});

describe("massing geometry", () => {
  it("gives every unit 4 storeys at 3.15 m floor-to-floor", () => {
    expect(massing.massing.storeys).toBe(4);
    expect(massing.massing.floor_to_floor_m).toBeCloseTo(3.15, 2);
    expect(massing.massing.total_height_m).toBeCloseTo(12.6, 2);
    expect(massing.villas.every((v) => v.storeys === 4)).toBe(true);
  });

  it("seats every villa within the surveyed elevation band", () => {
    for (const v of massing.villas) {
      expect(v.terrain_z_m).toBeGreaterThanOrEqual(massing.terrain.z_min);
      expect(v.terrain_z_m).toBeLessThanOrEqual(massing.terrain.z_max);
    }
  });

  it("keeps row A level to within 5 cm across its three units", () => {
    const a = massing.villas.filter((v) => v.unit_id.startsWith("A")).map((v) => v.terrain_z_m);
    expect(Math.max(...a) - Math.min(...a)).toBeLessThan(0.05);
  });
});

describe("mergeVillas", () => {
  const villas = mergeVillas(schedule, massing);

  it("produces one Villa per scheduled unit", () => {
    expect(villas).toHaveLength(19);
  });

  it("converts CAD (x, y) to three.js [x, z, -y]", () => {
    for (const v of villas) {
      expect(v.position[0]).toBeCloseTo(v.x, 6);
      expect(v.position[1]).toBeCloseTo(v.baseZ, 6);
      expect(v.position[2]).toBeCloseTo(-v.y, 6);
    }
  });

  it("flags sbuaKnown consistently with the sbua value", () => {
    for (const v of villas) expect(v.sbuaKnown).toBe(v.sbua !== null);
  });

  it("skips schedule entries with no geometry instead of fabricating a position", () => {
    const withGhost: UnitSchedule = {
      ...schedule,
      units: [...schedule.units, { ...schedule.units[0], unit_id: "Z9" }],
    };
    expect(mergeVillas(withGhost, massing)).toHaveLength(19);
  });

  it("groups into 5 terraces with the right counts", () => {
    const rows = villasByRow(villas);
    expect(rows.map((r) => r.row)).toEqual(["A", "B", "C", "D", "E"]);
    expect(rows.map((r) => r.villas.length)).toEqual([3, 4, 4, 5, 3]);
  });
});

describe("design reference", () => {
  it("carries the material library, lighting setups and shot list", () => {
    expect(design.material_library.length).toBeGreaterThanOrEqual(30);
    expect(design.lighting_setups.length).toBeGreaterThanOrEqual(4);
    expect(design.camera_shot_list.length).toBeGreaterThanOrEqual(10);
  });

  it("still marks the golden-hour setup as authored rather than referenced", () => {
    const golden = design.lighting_setups.find((l) => /GOLDEN/i.test(l.name));
    expect(golden).toBeDefined();
    expect(golden!.name + golden!.notes).toMatch(/AUTHORED|NOT REFERENCED/i);
  });
});

describe("vegetation", () => {
  it("has 194 palm placements", () => {
    expect(palms.count).toBe(194);
    expect(palms.palms).toHaveLength(194);
  });

  it("tags every palm with a transfer confidence", () => {
    const valid = new Set(["high", "medium", "low"]);
    expect(palms.palms.every((p) => valid.has(p.confidence))).toBe(true);
  });
});
