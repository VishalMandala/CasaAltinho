"use client";

import { useCallback } from "react";
import { Html } from "@react-three/drei";
import { useCasa, visibleVillas } from "@/lib/store";
import type { Villa } from "@/types/casa";

/** Clickable label above each villa. Positions come straight from the CAD-derived
 *  massing (x, terrain z + building height, -y). */
export function VillaMarkers() {
  const data = useCasa((s) => s.data);
  const rowFilter = useCasa((s) => s.rowFilter);
  const onlyKnown = useCasa((s) => s.showOnlyKnownSbua);
  const selectedId = useCasa((s) => s.selectedId);
  const select = useCasa((s) => s.select);
  const hover = useCasa((s) => s.hover);

  const onPick = useCallback(
    (v: Villa) => (e: { stopPropagation: () => void }) => {
      e.stopPropagation();
      select(selectedId === v.id ? null : v.id);
    },
    [select, selectedId],
  );

  if (!data) return null;
  const shown = visibleVillas(data.villas, rowFilter, onlyKnown);

  return (
    <>
      {shown.map((v) => (
        <group key={v.id} position={[v.position[0], v.baseZ + v.height + 3, v.position[2]]}>
          <Html center distanceFactor={110} zIndexRange={[10, 0]}>
            <button
              type="button"
              onClick={onPick(v)}
              onPointerEnter={() => hover(v.id)}
              onPointerLeave={() => hover(null)}
              className={[
                "select-none rounded-full border-2 px-2 py-0.5 text-xs font-bold shadow",
                "transition-colors duration-150 cursor-pointer",
                selectedId === v.id
                  ? "border-blue-700 bg-blue-700 text-white"
                  : "border-blue-700 bg-white/95 text-blue-700 hover:bg-blue-50",
              ].join(" ")}
              aria-label={`Villa ${v.id}, base level ${v.baseZ.toFixed(1)} metres`}
            >
              {v.id}
            </button>
          </Html>
        </group>
      ))}
    </>
  );
}
