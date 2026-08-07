"use client";

import { useMemo } from "react";
import * as THREE from "three";
import { typeForUnit } from "@/lib/data";
import { findVilla, useCasa } from "@/lib/store";

/**
 * Highlights the selected floor as a band on the villa mass, at its true elevation.
 *
 * Each mass is 4 storeys at 3.15 m floor-to-floor (the recurring CAD dimension), so
 * floor n occupies [baseZ + n*3.15, baseZ + (n+1)*3.15]. This keeps the 2D room
 * schedule and the 3D model in register without any interior geometry.
 *
 * Deliberately an overlay rather than real geometry: the villa is a single box, so a
 * band is an approximation that reads correctly at master-plan distance and will look
 * schematic up close. Traced footprints or the recovered render scene would replace it.
 */
export function FloorBand() {
  const data = useCasa((s) => s.data);
  const selectedId = useCasa((s) => s.selectedId);
  const activeFloor = useCasa((s) => s.activeFloor);

  const band = useMemo(() => {
    if (!data || !selectedId || !activeFloor) return null;
    const villa = findVilla(data.villas, selectedId);
    const vtype = typeForUnit(data.villaTypes, selectedId);
    if (!villa || !vtype) return null;

    const idx = vtype.floors.findIndex((f) => f.key === activeFloor);
    if (idx < 0) return null;

    // floors are ordered bottom-up in the canonical model
    const fh = vtype.floor_to_floor_m || 3.15;
    const yBottom = villa.baseZ + idx * fh;
    const [w, l] = villa.footprint;

    return {
      // a touch proud of the mass so it does not z-fight with the wall
      size: [w + 0.12, fh * 0.94, l + 0.12] as [number, number, number],
      position: [villa.position[0], yBottom + fh / 2, villa.position[2]] as [number, number, number],
      floorLabel: vtype.floors[idx].label,
      elevation: yBottom,
    };
  }, [data, selectedId, activeFloor]);

  if (!band) return null;

  return (
    <group position={band.position}>
      <mesh renderOrder={2}>
        <boxGeometry args={band.size} />
        <meshBasicMaterial
          color="#0b3fd0"
          transparent
          opacity={0.28}
          depthWrite={false}
          side={THREE.DoubleSide}
        />
      </mesh>
      <lineSegments renderOrder={3}>
        <edgesGeometry args={[new THREE.BoxGeometry(...band.size)]} />
        <lineBasicMaterial color="#0b3fd0" transparent opacity={0.9} depthTest={false} />
      </lineSegments>
    </group>
  );
}
