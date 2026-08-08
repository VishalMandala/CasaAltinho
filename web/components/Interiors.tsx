"use client";

import { useEffect, useMemo } from "react";
import * as THREE from "three";
import { useGLTF } from "@react-three/drei";
import { useCasa } from "@/lib/store";

const URL = "/models/interiors.draco.glb";
const DRACO = "/draco/";

/**
 * Interior fabric for all 19 villas — solid walls, columns, jali screens, railings,
 * stairs and floor slabs, extruded from the CAD floor plans.
 *
 * Loaded only when a villa is selected; the master-plan view has no use for it.
 *
 * Furniture is NO LONGER baked in here. It used to be category-sized boxes, placed
 * through stage 8's coordinate frame as if it were stage 13's — the two measure their
 * origin from different element sets, which put some floors up to 6.8 m out. Real
 * models are now placed by <Furnishings/> from furniture-placement.json, in the frame
 * this file uses.
 *
 * 218 kB Draco-compressed, from 909 kB. Regenerate after any pipeline change:
 *   npx @gltf-transform/cli draco _stage0/stage13/villas-interior.glb \
 *     web/public/models/interiors.draco.glb
 * (the uncompressed build is a pipeline intermediate and is not shipped)
 */
export function Interiors() {
  const { scene } = useGLTF(URL, DRACO);
  const selectedId = useCasa((s) => s.selectedId);
  const activeFloor = useCasa((s) => s.activeFloor);
  const root = useMemo(() => scene.clone(true), [scene]);

  useEffect(() => {
    // Same default-material problem as the site model: this GLB is vertex-coloured
    // with no glTF materials, so GLTFLoader hands every primitive metalness 1 /
    // roughness 1, which kills the diffuse term with no environment map present.
    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const m = o.material;
      if (m instanceof THREE.MeshStandardMaterial && m.metalness === 1 && m.roughness === 1) {
        const c = m.clone();
        c.metalness = 0;
        c.roughness = 0.85;
        o.material = c;
      }
    });
  }, [root]);

  useEffect(() => {
    // show only the selected villa's interior; hide the rest
    root.traverse((o) => {
      if (!o.name?.startsWith("villa_")) return;
      o.visible = !!selectedId && o.name === `villa_${selectedId}`;
    });
  }, [root, selectedId, activeFloor]);

  if (!selectedId) return null;
  return <primitive object={root} />;
}

useGLTF.preload(URL, DRACO);
