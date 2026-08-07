"use client";

import { useEffect, useMemo, useRef } from "react";
import * as THREE from "three";
import { useCasa } from "@/lib/store";

export interface PalmRecord {
  x: number;
  y: number;
  z: number;
  confidence: "high" | "medium" | "low";
  nearest_unit: string;
}

export interface PalmData {
  count: number;
  trunk_h_m: number;
  crown_d_m: number;
  geometry_note?: string;
  registration?: { rotation_deg: number; rms_m: number; max_m: number; basis: string };
  counts?: Record<string, number>;
  palms: PalmRecord[];
}

/**
 * 194 palms as two InstancedMeshes instead of 388 individual meshes.
 *
 * Desktop was already unconstrained (120 fps median before this change); the win
 * is 386 fewer draw calls, which is what matters on mobile GPUs and leaves headroom
 * for real palm assets later.
 */
export function Palms({ data }: { data: PalmData | null }) {
  const trunks = useRef<THREE.InstancedMesh>(null);
  const crowns = useRef<THREE.InstancedMesh>(null);
  const showLowConfidence = useCasa((s) => s.showLowConfidencePlanting);

  const shown = useMemo(
    () => (data ? data.palms.filter((p) => showLowConfidence || p.confidence !== "low") : []),
    [data, showLowConfidence],
  );

  const trunkGeo = useMemo(() => new THREE.CylinderGeometry(0.16, 0.22, 1, 6), []);
  const crownGeo = useMemo(() => new THREE.IcosahedronGeometry(0.5, 1), []);
  const trunkMat = useMemo(
    () => new THREE.MeshStandardMaterial({ color: "#A8794C", roughness: 0.52 }),
    [],
  );
  const crownMat = useMemo(
    () => new THREE.MeshStandardMaterial({ color: "#4A6B32", roughness: 0.7, flatShading: true }),
    [],
  );

  useEffect(() => {
    if (!data || !trunks.current || !crowns.current) return;
    const m = new THREE.Matrix4();
    const q = new THREE.Quaternion();
    const trunkH = data.trunk_h_m;
    const crownD = data.crown_d_m;

    shown.forEach((p, i) => {
      // deterministic per-palm variation, so the grove doesn't look stamped
      const seed = (p.x * 73.13 + p.y * 19.77) % 1;
      const hVar = 0.82 + seed * 0.36;
      const rot = seed * Math.PI * 2;

      m.compose(
        new THREE.Vector3(p.x, p.z + (trunkH * hVar) / 2, -p.y),
        q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot),
        new THREE.Vector3(1, trunkH * hVar, 1),
      );
      trunks.current!.setMatrixAt(i, m);

      const cd = crownD * (0.85 + seed * 0.3);
      m.compose(
        new THREE.Vector3(p.x, p.z + trunkH * hVar + cd * 0.18, -p.y),
        q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), rot),
        new THREE.Vector3(cd, cd * 0.55, cd),
      );
      crowns.current!.setMatrixAt(i, m);
    });

    trunks.current.count = shown.length;
    crowns.current.count = shown.length;
    trunks.current.instanceMatrix.needsUpdate = true;
    crowns.current.instanceMatrix.needsUpdate = true;
    trunks.current.computeBoundingSphere();
    crowns.current.computeBoundingSphere();
  }, [data, shown]);

  if (!data || shown.length === 0) return null;

  return (
    <group>
      <instancedMesh
        ref={trunks}
        args={[trunkGeo, trunkMat, data.palms.length]}
        castShadow
        receiveShadow
        frustumCulled
      />
      <instancedMesh
        ref={crowns}
        args={[crownGeo, crownMat, data.palms.length]}
        castShadow
        receiveShadow
        frustumCulled
      />
    </group>
  );
}
