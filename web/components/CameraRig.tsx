"use client";

import { useEffect, useMemo, useRef } from "react";
import { useFrame, useThree } from "@react-three/fiber";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import * as THREE from "three";
import { findVilla, useCasa } from "@/lib/store";
import { buildTour } from "@/lib/tour";

/**
 * Camera choreography.
 *
 * Eased rather than snapped, and never rolled: the design reference records that
 * every reference render has parallel verticals, so the rig moves position and
 * target together and leaves up as +Y.
 */
export function CameraRig({
  controls,
}: {
  controls: React.RefObject<OrbitControlsImpl | null>;
}) {
  const { camera } = useThree();
  const data = useCasa((s) => s.data);
  const selectedId = useCasa((s) => s.selectedId);
  const mode = useCasa((s) => s.mode);
  const tourActive = useCasa((s) => s.tourActive);
  const tourIndex = useCasa((s) => s.tourIndex);
  const nextShot = useCasa((s) => s.nextShot);

  const wantPos = useRef(new THREE.Vector3());
  const wantTarget = useRef(new THREE.Vector3());
  const active = useRef(false);
  const holdUntil = useRef(0);

  const tour = useMemo(() => {
    if (!data) return [];
    return buildTour(data.design.camera_shot_list, data.villas, data.massing);
  }, [data]);

  useEffect(() => {
    if (!data) return;
    const [w, h] = data.massing.site_extent_m;
    const zMid = (data.massing.terrain.z_min + data.massing.terrain.z_max) / 2;

    if (tourActive && tour.length > 0) {
      const k = tour[tourIndex % tour.length];
      wantPos.current.copy(k.position);
      wantTarget.current.copy(k.target);
      holdUntil.current = performance.now() + k.durationS * 1000;
      active.current = true;
      return;
    }

    const villa = findVilla(data.villas, selectedId);
    if (villa && mode === "villa") {
      // Distance derived from building diagonal and FOV, so E1 (631 sqm) and a
      // B/D unit frame equally well.
      const diag = Math.hypot(villa.footprint[0], villa.footprint[1], villa.height);
      const fov = (camera as THREE.PerspectiveCamera).fov ?? 38;
      const dist = (diag * 1.9) / (2 * Math.tan((fov * Math.PI) / 360));
      const t = new THREE.Vector3(
        villa.position[0],
        villa.baseZ + villa.height * 0.45,
        villa.position[2],
      );
      wantTarget.current.copy(t);
      wantPos.current.set(t.x + dist * 0.62, t.y + dist * 0.52, t.z + dist * 0.62);
    } else {
      const t = new THREE.Vector3(w / 2, zMid, -h / 2);
      wantTarget.current.copy(t);
      wantPos.current.set(t.x + 150, zMid + 135, t.z + 175);
    }
    holdUntil.current = 0;
    active.current = true;
  }, [data, selectedId, mode, tourActive, tourIndex, tour, camera]);

  useFrame((_, delta) => {
    if (!controls.current) return;

    if (active.current) {
      const k = 1 - Math.pow(tourActive ? 0.08 : 0.0022, delta);
      camera.position.lerp(wantPos.current, k);
      controls.current.target.lerp(wantTarget.current, k);
      controls.current.update();
      if (
        camera.position.distanceTo(wantPos.current) < 0.35 &&
        controls.current.target.distanceTo(wantTarget.current) < 0.35
      ) {
        active.current = false;
      }
    }

    // advance the tour once the shot's stated duration has elapsed
    if (tourActive && holdUntil.current > 0 && performance.now() > holdUntil.current) {
      holdUntil.current = 0;
      nextShot();
    }
  });

  return null;
}
