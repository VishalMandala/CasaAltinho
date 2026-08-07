/**
 * Tour keyframe derivation.
 *
 * The design reference's shot list is prose — "approximately 32 mm elevated exterior
 * at 8-9 m", "-35 deg downward". buildTour turns that into camera keyframes, so these
 * tests pin the parsing behaviour and, importantly, the honesty flag: a shot whose
 * height could not be read must be marked `derived: false` so the UI can say so.
 */
import { describe, expect, it } from "vitest";
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { buildTour } from "@/lib/tour";
import { mergeVillas } from "@/lib/data";
import type { CameraShot, DesignReference, Massing, UnitSchedule } from "@/types/casa";

const PUB = join(__dirname, "..", "public", "data");
const read = <T>(f: string): T => JSON.parse(readFileSync(join(PUB, f), "utf8")) as T;

const schedule = read<UnitSchedule>("unit-schedule.json");
const massing = read<Massing>("massing.json");
const design = read<DesignReference>("design-reference.json");
const villas = mergeVillas(schedule, massing);

const shot = (o: Partial<CameraShot>): CameraShot => ({
  chapter: "", shot_name: "", height_m: "", pitch: "",
  movement: "", duration_s: "", notes: "", ...o,
});

describe("buildTour on the real shot list", () => {
  const tour = buildTour(design.camera_shot_list, villas, massing);

  it("produces one keyframe per shot", () => {
    expect(tour).toHaveLength(design.camera_shot_list.length);
  });

  it("gives every keyframe a finite position and target", () => {
    for (const k of tour) {
      for (const c of [k.position.x, k.position.y, k.position.z, k.target.x, k.target.y, k.target.z]) {
        expect(Number.isFinite(c)).toBe(true);
      }
    }
  });

  it("never places the camera below the lowest terrain", () => {
    for (const k of tour) expect(k.position.y).toBeGreaterThan(massing.terrain.z_min - 1);
  });

  it("gives every shot a sane duration", () => {
    for (const k of tour) {
      expect(k.durationS).toBeGreaterThanOrEqual(3);
      expect(k.durationS).toBeLessThan(120);
    }
  });

  it("does not stack consecutive shots in the same place", () => {
    for (let i = 1; i < tour.length; i++) {
      expect(tour[i].position.distanceTo(tour[i - 1].position)).toBeGreaterThan(0.5);
    }
  });
});

describe("height and pitch parsing", () => {
  it("takes the midpoint of a range", () => {
    const [k] = buildTour([shot({ height_m: "8-9 m", pitch: "-35 deg" })], villas, massing);
    expect(k.derived).toBe(true);
    // 8.5 m above the lowest terrain when no villa is named
    expect(k.position.y).toBeCloseTo(massing.terrain.z_min + 8.5, 1);
  });

  it("reads a single value", () => {
    const [k] = buildTour([shot({ height_m: "45", pitch: "-30" })], villas, massing);
    expect(k.position.y).toBeCloseTo(massing.terrain.z_min + 45, 1);
  });

  it("flags a shot whose height could not be read", () => {
    const [k] = buildTour([shot({ height_m: "eye level", pitch: "level" })], villas, massing);
    expect(k.derived).toBe(false);
  });

  it("targets a villa when the shot names one", () => {
    const [k] = buildTour([shot({ notes: "hero approach to Villa E1" })], villas, massing);
    const e1 = villas.find((v) => v.id === "E1")!;
    expect(k.target.x).toBeCloseTo(e1.position[0], 1);
    expect(k.target.z).toBeCloseTo(e1.position[2], 1);
  });

  it("frames the site centre when no villa is named", () => {
    const [k] = buildTour([shot({ notes: "wide establishing over the whole scheme" })], villas, massing);
    expect(k.target.x).toBeCloseTo(massing.site_extent_m[0] / 2, 1);
    expect(k.target.z).toBeCloseTo(-massing.site_extent_m[1] / 2, 1);
  });

  it("does not let A1 shadow a mention of A10-style ids", () => {
    // no A10 exists, so a stray token must not resolve to A1
    const [k] = buildTour([shot({ notes: "pass over plot A10 boundary" })], villas, massing);
    expect(k.target.x).toBeCloseTo(massing.site_extent_m[0] / 2, 1);
  });

  it("survives a completely empty shot without throwing", () => {
    expect(() => buildTour([shot({})], villas, massing)).not.toThrow();
  });
});
