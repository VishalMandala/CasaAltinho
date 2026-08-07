/**
 * Villa type model (Phases 1-4).
 *
 * The room schedule is merged from two sources with genuinely uneven coverage, so
 * these guard the merge rules and — importantly — the honesty of the result: no
 * fabricated areas, no floor presented as complete when it is not, and the LIFT
 * canary that proved the extraction was correct in the first place.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { UnitSchedule, VillaTypes, PlanManifest, PlanManifestEntry } from "@/types/casa";

const P = (...p: string[]) => join(__dirname, "..", "public", ...p);
const read = <T>(...p: string[]): T => JSON.parse(readFileSync(P(...p), "utf8")) as T;

const types = read<VillaTypes>("data", "villa-types.json");
const schedule = read<UnitSchedule>("data", "unit-schedule.json");
const plans = read<PlanManifest>("plans", "manifest.json");

describe("type coverage", () => {
  it("maps all 19 units exactly once", () => {
    const mapped = types.types.flatMap((t) => t.applies_to).sort();
    const all = schedule.units.map((u) => u.unit_id).sort();
    expect(mapped).toEqual(all);
    expect(new Set(mapped).size).toBe(19);
    expect(types.validation.every_unit_mapped_once).toBe(true);
  });

  it("gives every type 4 storeys at 3.15 m", () => {
    for (const t of types.types) {
      expect(t.storeys).toBe(4);
      expect(t.floor_to_floor_m).toBeCloseTo(3.15, 2);
      expect(t.height_m).toBeCloseTo(12.6, 2);
    }
  });

  it("keeps SBUA consistent with the unit schedule", () => {
    for (const t of types.types) {
      for (const id of t.applies_to) {
        const u = schedule.units.find((x) => x.unit_id === id)!;
        if (t.sbua_sqm === null) expect(u.sbua_sqm).toBeNull();
        else expect(u.sbua_sqm).toBeCloseTo(t.sbua_sqm, 2);
      }
    }
  });
});

describe("room data honesty", () => {
  it("never invents a floor area", () => {
    for (const t of types.types) {
      for (const f of t.floors) {
        if (f.area_sqm !== null) expect(f.area_sqm).toBeGreaterThan(0);
        else expect(f.area_source).toMatch(/unknown/i);
      }
    }
  });

  it("labels every populated floor with its source", () => {
    for (const t of types.types) {
      for (const f of t.floors) {
        if (f.room_count > 0)
          expect(["cad", "brochure", "brochure-transcribed"]).toContain(f.rooms_source);
        else expect(f.rooms_source).toBeNull();
      }
    }
  });

  it("room sums never exceed the stated floor area", () => {
    for (const t of types.types) {
      for (const f of t.floors) {
        if (f.area_sqm && f.room_sum_sqm) expect(f.room_sum_sqm).toBeLessThanOrEqual(f.area_sqm);
      }
    }
  });

  it("has room data for every type, including A-1", () => {
    // A-1's brochure page is raster, so its schedule was read from the plan image
    // and transcribed. It must be labelled as a transcription, not passed off as parsed.
    for (const t of types.types) expect(t.has_room_data).toBe(true);
    expect(types.validation.types_without_room_data).toEqual([]);

    const a1 = types.types.find((t) => t.applies_to.includes("A1"))!;
    const sources = new Set(a1.floors.filter((f) => f.room_count > 0).map((f) => f.rooms_source));
    expect([...sources]).toEqual(["brochure-transcribed"]);
    expect(a1.transcription_note).toMatch(/raster|read from the plan image/i);
  });

  it("keeps A-1 room sums inside the plausible carpet-to-gross band", () => {
    const a1 = types.types.find((t) => t.applies_to.includes("A1"))!;
    for (const f of a1.floors) {
      expect(f.room_sum_pct_of_floor).toBeGreaterThan(50);
      expect(f.room_sum_pct_of_floor).toBeLessThanOrEqual(100);
    }
  });
});

describe("LIFT canary — proves the extraction pairing is sound", () => {
  it("every lift is 1.65 x 1.65", () => {
    const lifts = types.types.flatMap((t) =>
      t.floors.flatMap((f) => f.rooms.filter((r) => /LIFT/i.test(r.name))),
    );
    expect(lifts.length).toBeGreaterThan(0);
    for (const l of lifts) {
      expect(l.w_m).toBeGreaterThanOrEqual(1.6);
      expect(l.w_m).toBeLessThanOrEqual(1.75);
      expect(l.h_m).toBeCloseTo(1.65, 1);
    }
  });

  it("has no room whose area is implausible for its name", () => {
    const bad: string[] = [];
    for (const t of types.types) {
      for (const f of t.floors) {
        for (const r of f.rooms) {
          if (/LIFT/i.test(r.name) && r.area_sqm > 4) bad.push(`${r.name} ${r.area_sqm}`);
          if (/TOILET/i.test(r.name) && r.area_sqm > 14) bad.push(`${r.name} ${r.area_sqm}`);
        }
      }
    }
    expect(bad).toEqual([]);
  });
});

describe("floor plan images", () => {
  const entries = Object.entries(plans).filter(
    ([k, v]) => !k.startsWith("_") && typeof v === "object",
  ) as [string, PlanManifestEntry][];

  it("has a manifest entry per type that has plans", () => {
    expect(entries.length).toBeGreaterThanOrEqual(4);
  });

  it("gives every plan a real image path and intrinsic size", () => {
    for (const [, e] of entries) {
      for (const f of e.floors) {
        expect(f.image).toMatch(/^\/plans\/.+\.webp$/);
        expect(f.w).toBeGreaterThan(100);
        expect(f.h).toBeGreaterThan(100);
        expect(f.bytes).toBeGreaterThan(1000);
      }
    }
  });

  it("references type ids that exist in the type model", () => {
    const ids = new Set(types.types.map((t) => t.id));
    for (const [k] of entries) expect(ids.has(k)).toBe(true);
  });

  it("keeps the raster caveat in the manifest", () => {
    expect(String(plans["_note"])).toMatch(/raster|only room information/i);
  });
});
