"use client";

import { Suspense, useEffect, useMemo, useState } from "react";
import { Clone, useGLTF } from "@react-three/drei";
import { useCasa } from "@/lib/store";
import type { FurnitureManifest, FurniturePlacement } from "@/types/casa";

const MANIFEST = "/data/furniture-placement.json";
const DRACO = "/draco/";

/**
 * Real furniture models placed from the CAD schedule.
 *
 * Replaces the category-sized boxes that stage 13 baked into interiors.draco.glb.
 * 21 GLB models — 14 CC0 pieces from Poly Haven, 7 authored here — instanced across
 * 476 placements, ~25 per villa. Draco-compressed: 7.2 MB to 2.2 MB.
 *
 * Only the selected villa renders, so the visible cost is ~25 clones rather than 476,
 * and only the handful of distinct models on that villa are ever fetched. The
 * master-plan view draws none of it.
 */
function ModelGroup({ model, items }: { model: string; items: FurniturePlacement[] }) {
  const { scene } = useGLTF(`/models/furniture/${model}.glb`, DRACO);
  return (
    <>
      {items.map((p, i) => (
        <Clone
          key={`${p.unit}-${p.floor}-${i}`}
          object={scene}
          position={[p.x, p.y, p.z]}
          rotation={[0, p.rot_y, 0]}
        />
      ))}
    </>
  );
}

export function Furnishings() {
  const [manifest, setManifest] = useState<FurnitureManifest | null>(null);
  const selectedId = useCasa((s) => s.selectedId);
  const activeFloor = useCasa((s) => s.activeFloor);

  // fetched rather than bundled: 124 kB of placement data is dead weight on the
  // master-plan view, which never shows an interior
  useEffect(() => {
    if (!selectedId || manifest) return;
    let live = true;
    fetch(MANIFEST)
      .then((r) => (r.ok ? r.json() : null))
      .then((d: FurnitureManifest | null) => {
        if (live && d) setManifest(d);
      })
      .catch(() => {
        /* furniture is an enhancement; the villa still reads without it */
      });
    return () => {
      live = false;
    };
  }, [selectedId, manifest]);

  const groups = useMemo(() => {
    if (!manifest || !selectedId) return [];
    const mine = manifest.placements.filter(
      (p) => p.unit === selectedId && (!activeFloor || p.floor === activeFloor),
    );
    const by = new Map<string, FurniturePlacement[]>();
    for (const p of mine) {
      const list = by.get(p.model);
      if (list) list.push(p);
      else by.set(p.model, [p]);
    }
    return [...by.entries()];
  }, [manifest, selectedId, activeFloor]);

  if (!selectedId || !groups.length) return null;

  return (
    <Suspense fallback={null}>
      {groups.map(([model, items]) => (
        <ModelGroup key={model} model={model} items={items} />
      ))}
    </Suspense>
  );
}
