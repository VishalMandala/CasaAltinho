import * as THREE from "three";
import type { CameraShot, Villa } from "@/types/casa";
import type { Massing } from "@/types/casa";

/**
 * The design reference's camera_shot_list is prose — "approximately 32 mm elevated
 * exterior at 8-9 m", "-35 deg downward". This converts each shot into a concrete
 * keyframe against the real site geometry.
 *
 * Where a shot names a villa or a row, it targets that. Otherwise it frames the
 * site, orbiting by shot index so consecutive shots do not sit on top of each other.
 */

export interface TourKeyframe {
  index: number;
  chapter: string;
  name: string;
  notes: string;
  durationS: number;
  position: THREE.Vector3;
  target: THREE.Vector3;
  /** true when height/pitch came from the reference rather than a fallback */
  derived: boolean;
}

/** Pull the first number, or the midpoint of a "8-9" style range. */
function firstNumber(s: string | undefined, fallback: number): number {
  if (!s) return fallback;
  const range = s.match(/(-?\d+(?:\.\d+)?)\s*[-–]\s*(-?\d+(?:\.\d+)?)/);
  if (range) return (Number(range[1]) + Number(range[2])) / 2;
  const one = s.match(/-?\d+(?:\.\d+)?/);
  return one ? Number(one[0]) : fallback;
}

function findVillaMention(text: string, villas: Villa[]): Villa | null {
  const up = text.toUpperCase();
  // longest ids first so "E1" doesn't shadow nothing / "A1" doesn't match "A10"
  const sorted = [...villas].sort((a, b) => b.id.length - a.id.length);
  for (const v of sorted) {
    if (new RegExp(`\\b${v.id}\\b`).test(up)) return v;
  }
  return null;
}

export function buildTour(
  shots: CameraShot[],
  villas: Villa[],
  massing: Massing,
): TourKeyframe[] {
  const [W, H] = massing.site_extent_m;
  const zMin = massing.terrain.z_min;
  const zMax = massing.terrain.z_max;
  const centre = new THREE.Vector3(W / 2, (zMin + zMax) / 2, -H / 2);
  const siteRadius = Math.hypot(W, H) / 2;

  return shots.map((s, i) => {
    const text = `${s.chapter} ${s.shot_name} ${s.notes}`;
    const villa = findVillaMention(text, villas);

    // height above ground, from the reference where stated
    const rawH = firstNumber(s.height_m, NaN);
    const derived = Number.isFinite(rawH);
    const heightAbove = derived ? Math.max(1.4, rawH) : 60;

    // pitch downward, negative in the reference
    const rawPitch = firstNumber(s.pitch, NaN);
    const pitchDeg = Number.isFinite(rawPitch) ? Math.abs(rawPitch) : 30;
    const pitch = THREE.MathUtils.clamp(pitchDeg, 4, 78) * (Math.PI / 180);

    const target = villa
      ? new THREE.Vector3(villa.position[0], villa.baseZ + villa.height * 0.45, villa.position[2])
      : centre.clone();

    // orbit so successive shots vary; golden-angle keeps them well spread
    const az = (i * 137.5 * Math.PI) / 180 + Math.PI * 0.25;
    const groundZ = villa ? villa.baseZ : zMin;
    const eye = groundZ + heightAbove;
    // horizontal distance implied by the pitch and the height difference
    const dy = Math.max(eye - target.y, 1);
    const horiz = THREE.MathUtils.clamp(dy / Math.tan(pitch), 12, siteRadius * 2.6);

    const position = new THREE.Vector3(
      target.x + Math.cos(az) * horiz,
      eye,
      target.z + Math.sin(az) * horiz,
    );

    return {
      index: i,
      chapter: s.chapter || `Shot ${i + 1}`,
      name: s.shot_name || "",
      notes: s.notes || "",
      durationS: Math.max(3, firstNumber(s.duration_s, 7)),
      position,
      target,
      derived,
    };
  });
}
