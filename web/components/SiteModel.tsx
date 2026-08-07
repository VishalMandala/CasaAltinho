"use client";

import { useEffect, useMemo } from "react";
import { useGLTF } from "@react-three/drei";
import * as THREE from "three";
import { useCasa } from "@/lib/store";

/** Articulated site model: terraced terrain, roads, retaining walls, 19 villas with
 *  per-storey slab articulation and their rooftop pools at real dimensions, and 194
 *  coconut palms with frond geometry. Palms are baked in here rather than instanced
 *  because each carries its own trunk lean and frond spread. */
const MODEL_URL = "/models/full.draco.glb";

/** Draco decoder is served from /public/draco rather than drei's default CDN path.
 *  A CDN fetch here would suspend the boundary offline and blank the scene — the
 *  same failure mode <Environment preset> caused. */
const DRACO_PATH = "/draco/";

/**
 * The CAD-derived site model: terraced terrain, roads, retaining walls,
 * villa masses and palms. Node names carry semantics (villa_A1, road_3,
 * retain_7, palm_t_12, terrain), which is what selection and styling key off.
 */
export function SiteModel() {
  const { scene } = useGLTF(MODEL_URL, DRACO_PATH);
  const selectedId = useCasa((s) => s.selectedId);
  const hoveredId = useCasa((s) => s.hoveredId);
  const lightingKey = useCasa((s) => s.lighting);

  // Clone so React StrictMode double-mount can't mutate the cached GLTF.
  const root = useMemo(() => scene.clone(true), [scene]);

  useEffect(() => {
    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      o.castShadow = true;
      o.receiveShadow = true;
      const mat = o.material;
      if (mat instanceof THREE.MeshStandardMaterial) {
        // glTF materials arrive shared; make per-node so highlighting is local
        if (!mat.userData.__cloned) {
          const m = mat.clone();
          m.userData.__cloned = true;
          o.material = m;
        }
        const m = o.material as THREE.MeshStandardMaterial;
        // full.draco.glb carries per-vertex colour but NO glTF materials, so every
        // primitive gets GLTFLoader's default material — which is metalness 1,
        // roughness 1. A fully metallic surface has no diffuse term, and this scene
        // deliberately ships without an environment map (drei's <Environment preset>
        // fetches an HDRI from a CDN and suspended the whole scene). The result is a
        // dim, desaturated site. These are stone, render and timber: dielectric.
        if (m.metalness === 1 && m.roughness === 1) {
          m.metalness = 0;
          m.roughness = 0.82;
          m.needsUpdate = true;
        }
      }
    });
  }, [root]);

  useEffect(() => {
    // The design reference's night/dusk setups are explicitly two-temperature:
    // warm interior practicals at 2700-3000 K against a cool 7000-9000 K sky dome,
    // and it warns that collapsing the bands makes the frame read "dark" rather
    // than "evening". With no interior geometry, the villa masses stand in for lit
    // interiors via an emissive warm term.
    const evening = lightingKey === "night" || lightingKey === "dusk";
    const practicalWarmth = lightingKey === "night" ? 0.5 : 0.28;

    root.traverse((o) => {
      if (!(o instanceof THREE.Mesh)) return;
      const name = o.name || "";
      if (!name.startsWith("villa_")) return;
      const id = name.slice("villa_".length);
      const mat = o.material;
      if (!(mat instanceof THREE.MeshStandardMaterial)) return;
      const isSelected = selectedId === id;
      const isHovered = hoveredId === id;

      if (isSelected) {
        mat.emissive.set("#0b3fd0");
        mat.emissiveIntensity = 0.35;
      } else if (isHovered) {
        mat.emissive.set("#6b8cff");
        mat.emissiveIntensity = 0.18;
      } else if (evening) {
        mat.emissive.set("#D8B888"); // ~2800 K, per the reference
        mat.emissiveIntensity = practicalWarmth;
      } else {
        mat.emissive.set("#000000");
        mat.emissiveIntensity = 0;
      }
      mat.needsUpdate = true;
    });
  }, [root, selectedId, hoveredId, lightingKey]);

  return <primitive object={root} />;
}

useGLTF.preload(MODEL_URL, DRACO_PATH);
