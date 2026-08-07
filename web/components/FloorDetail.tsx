"use client";

import { useEffect, useMemo } from "react";
import { planImage, typeForUnit } from "@/lib/data";
import { findVilla, useCasa } from "@/lib/store";
import type { TypeFloor } from "@/types/casa";

/**
 * Floor selector and room schedule for the selected villa.
 *
 * Room data comes from two sources merged in Phase 4 — the CAD drawings and the
 * brochure — and coverage genuinely varies by floor. Rather than presenting a
 * short list as if it were complete, each floor states its source and how much of
 * the stated floor area the listed rooms account for.
 */
export function FloorDetail() {
  const data = useCasa((s) => s.data);
  const selectedId = useCasa((s) => s.selectedId);
  const activeFloor = useCasa((s) => s.activeFloor);
  const setActiveFloor = useCasa((s) => s.setActiveFloor);

  const villa = data ? findVilla(data.villas, selectedId) : null;
  const vtype = data && selectedId ? typeForUnit(data.villaTypes, selectedId) : null;

  const floors = useMemo(() => vtype?.floors ?? [], [vtype]);

  // default to the richest floor when the selection changes
  useEffect(() => {
    if (!floors.length) {
      setActiveFloor(null);
      return;
    }
    const best = [...floors].sort((a, b) => b.room_count - a.room_count)[0];
    setActiveFloor(best.key);
  }, [floors, setActiveFloor]);

  if (!villa || !vtype) return null;

  const floor = floors.find((f) => f.key === activeFloor) ?? floors[0] ?? null;
  const plan = data && floor ? planImage(data.plans, vtype.id, floor.key) : null;
  const siblings = vtype.applies_to.filter((u) => u !== villa.id);

  return (
    <div className="border-t border-stone-200 bg-white px-4 py-3">
      <div className="mb-2 flex items-baseline justify-between gap-2">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-stone-500">
          Floor plan
        </h3>
        <span className="truncate text-[11px] text-stone-400" title={vtype.label}>
          {vtype.label}
        </span>
      </div>

      {siblings.length > 0 && (
        <p className="mb-2 text-[11px] leading-snug text-stone-500">
          Type shared with {siblings.join(", ")}
        </p>
      )}

      {!vtype.has_room_data && (
        <p className="mb-2 rounded bg-amber-50 px-2 py-1.5 text-[11px] leading-snug text-amber-800">
          No machine-readable room schedule exists for this type — no CAD floor-plan sheet,
          and the brochure page is a flat image. The plan below is the only room
          information available.
        </p>
      )}

      {(
        <>
          <div
            role="tablist"
            aria-label="Floor"
            className="mb-2 flex gap-1 overflow-x-auto pb-0.5"
          >
            {floors.map((f) => (
              <button
                key={f.key}
                role="tab"
                aria-selected={f.key === floor?.key}
                onClick={() => setActiveFloor(f.key)}
                className={[
                  "shrink-0 rounded px-2 py-1 text-xs font-medium transition-colors",
                  f.key === floor?.key
                    ? "bg-blue-700 text-white"
                    : "bg-stone-100 text-stone-600 hover:bg-stone-200",
                  f.coverage === "none" ? "opacity-50" : "",
                ].join(" ")}
                title={f.area_sqm ? `${f.area_sqm.toFixed(2)} m²` : "area unknown"}
              >
                {f.label}
              </button>
            ))}
          </div>

          {plan && (
            <a
              href={plan.image}
              target="_blank"
              rel="noreferrer"
              className="mb-2 block overflow-hidden rounded border border-stone-200 bg-white"
              title="Open the full-size floor plan"
            >
              {/* brochure raster; intrinsic size from the manifest avoids layout shift */}
              {/* eslint-disable-next-line @next/next/no-img-element */}
              <img
                src={plan.image}
                alt={`${vtype.label} — ${floor?.label ?? ""} floor plan`}
                width={plan.w}
                height={plan.h}
                loading="lazy"
                className="h-auto w-full"
              />
            </a>
          )}

          {floor && vtype.has_room_data && <FloorBody floor={floor} />}
        </>
      )}
    </div>
  );
}

function FloorBody({ floor }: { floor: TypeFloor }) {
  if (floor.room_count === 0) {
    return (
      <p className="rounded bg-stone-50 px-2 py-1.5 text-[11px] leading-snug text-stone-600">
        No room labels are recorded for this floor in either source.
        {floor.area_sqm ? ` Stated floor area is ${floor.area_sqm.toFixed(2)} m².` : ""}
      </p>
    );
  }

  return (
    <>
      <div className="mb-1.5 flex items-baseline justify-between text-[11px] text-stone-500">
        <span>
          {floor.area_sqm ? (
            <>
              <span className="font-medium tabular-nums text-stone-700">
                {floor.area_sqm.toFixed(2)} m²
              </span>{" "}
              floor area
            </>
          ) : (
            <span className="text-amber-700">floor area unknown</span>
          )}
        </span>
        <span className="tabular-nums">
          {floor.room_count} rooms · {floor.room_sum_sqm.toFixed(1)} m²
        </span>
      </div>

      <table className="w-full text-xs">
        <tbody>
          {floor.rooms.map((r, i) => (
            <tr key={`${r.name}-${i}`} className="border-b border-stone-100 last:border-0">
              <td className="py-1 pr-2 text-stone-700">{r.name}</td>
              <td className="py-1 whitespace-nowrap text-right tabular-nums text-stone-500">
                {r.w_m.toFixed(2)} × {r.h_m.toFixed(2)}
              </td>
              <td className="w-14 py-1 text-right tabular-nums font-medium text-stone-800">
                {r.area_sqm.toFixed(1)}
              </td>
            </tr>
          ))}
        </tbody>
      </table>

      <p className="mt-1.5 text-[10px] leading-snug text-stone-400">
        {floor.rooms_source === "brochure" ? "From the brochure floor plan" : "From the CAD drawing"}
        {floor.room_sum_pct_of_floor
          ? ` · listed rooms account for ${floor.room_sum_pct_of_floor.toFixed(0)}% of the stated floor area`
          : ""}
        {floor.coverage === "partial" || floor.coverage === "sparse"
          ? " · some rooms on this floor are unlabelled in the source"
          : ""}
      </p>
    </>
  );
}
