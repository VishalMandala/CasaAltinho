"use client";

import { motion, AnimatePresence } from "framer-motion";
import { findVilla, useCasa, visibleVillas } from "@/lib/store";
import { villasByRow } from "@/lib/data";
import { FloorDetail } from "@/components/FloorDetail";

/**
 * Master plan panel.
 *
 * Desktop: fixed left column.
 * Mobile:  bottom sheet. Two fixed-width panels on a 375 px viewport occluded the
 *          entire canvas, so on small screens this collapses to a summary bar the
 *          user expands on demand and the 3D view keeps the screen.
 */
export function MasterPlanPanel() {
  const data = useCasa((s) => s.data);
  const loading = useCasa((s) => s.loading);
  const error = useCasa((s) => s.error);
  const selectedId = useCasa((s) => s.selectedId);
  const rowFilter = useCasa((s) => s.rowFilter);
  const onlyKnown = useCasa((s) => s.showOnlyKnownSbua);
  const listOpen = useCasa((s) => s.listOpen);
  const select = useCasa((s) => s.select);
  const hover = useCasa((s) => s.hover);
  const setRowFilter = useCasa((s) => s.setRowFilter);
  const toggleKnownSbua = useCasa((s) => s.toggleKnownSbua);
  const toggleList = useCasa((s) => s.toggleList);

  if (error) {
    return (
      <aside className={shell()}>
        <p className="p-4 text-sm text-red-700">Failed to load site data: {error}</p>
      </aside>
    );
  }
  if (loading || !data) {
    return (
      <aside className={shell()}>
        <p className="p-4 text-sm text-stone-600">Loading site data…</p>
      </aside>
    );
  }

  const rows = villasByRow(data.villas);
  const shown = visibleVillas(data.villas, rowFilter, onlyKnown);
  const selected = findVilla(data.villas, selectedId);
  const risers = data.terraced.risers_m;

  return (
    <aside className={shell()}>
      <header className="flex items-center gap-3 border-b border-stone-200 px-4 py-3">
        <div className="min-w-0 flex-1">
          <h1 className="truncate text-base font-semibold tracking-wide text-stone-800 md:text-lg">
            CASA ALTINHO
          </h1>
          <p className="truncate text-[11px] text-stone-500 md:text-xs">
            {data.schedule.total_units} villas · Nerul, North Goa · RERA {data.schedule.rera}
          </p>
        </div>
        {/* expand/collapse is mobile-only */}
        <button
          type="button"
          onClick={toggleList}
          className="shrink-0 rounded bg-stone-100 px-3 py-1.5 text-xs font-medium text-stone-700 md:hidden"
          aria-expanded={listOpen}
        >
          {listOpen ? "Hide" : "Units"}
        </button>
      </header>

      <div className={listOpen ? "flex min-h-0 flex-1 flex-col" : "hidden md:flex md:min-h-0 md:flex-1 md:flex-col"}>
        <div className="flex flex-wrap gap-1 border-b border-stone-200 px-4 py-2">
          <button type="button" onClick={() => setRowFilter(null)} className={chip(rowFilter === null)}>
            All
          </button>
          {rows.map(({ row, villas }) => (
            <button
              key={row}
              type="button"
              onClick={() => setRowFilter(rowFilter === row ? null : row)}
              className={chip(rowFilter === row)}
              title={`Terrace ${row} — ${villas.length} units`}
            >
              {row}
              <span className="ml-1 opacity-60">{villas.length}</span>
            </button>
          ))}
        </div>

        <label className="flex cursor-pointer items-center gap-2 border-b border-stone-200 px-4 py-2 text-xs text-stone-600">
          <input type="checkbox" checked={onlyKnown} onChange={toggleKnownSbua} />
          Only units with verified SBUA
          <span className="ml-auto tabular-nums text-stone-400">{shown.length}</span>
        </label>

        <div className="min-h-0 flex-1 overflow-y-auto px-2 py-2">
          {rows
            .filter(({ row }) => rowFilter === null || row === rowFilter)
            .map(({ row, villas }) => {
              const plat = data.terraced.rows[row]?.platform_z_m;
              const riserKey = Object.keys(risers).find((k) => k.startsWith(`${row}->`));
              return (
                <section key={row} className="mb-3">
                  <div className="flex items-baseline justify-between px-2">
                    <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-500">
                      Terrace {row}
                    </h2>
                    <span className="text-[11px] tabular-nums text-stone-400">
                      {plat !== undefined ? `${plat.toFixed(2)} m` : ""}
                      {riserKey ? ` · ↓${risers[riserKey].toFixed(2)} m` : ""}
                    </span>
                  </div>
                  <ul className="mt-1">
                    {villas
                      .filter((v) => !onlyKnown || v.sbuaKnown)
                      .map((v) => (
                        <li key={v.id}>
                          <button
                            type="button"
                            onClick={() => select(selectedId === v.id ? null : v.id)}
                            onPointerEnter={() => hover(v.id)}
                            onPointerLeave={() => hover(null)}
                            className={[
                              "flex w-full items-center justify-between rounded px-2 py-1.5 text-left text-sm",
                              selectedId === v.id
                                ? "bg-blue-700 text-white"
                                : "text-stone-700 hover:bg-stone-100",
                            ].join(" ")}
                          >
                            <span className="font-medium">{v.id}</span>
                            <span className="tabular-nums text-xs opacity-75">
                              {v.sbua ? `${v.sbua.toFixed(0)} m²` : "SBUA n/a"}
                            </span>
                          </button>
                        </li>
                      ))}
                  </ul>
                </section>
              );
            })}
        </div>
      </div>

      <AnimatePresence>
        {selected && (
          <motion.div
            initial={{ height: 0, opacity: 0 }}
            animate={{ height: "auto", opacity: 1 }}
            exit={{ height: 0, opacity: 0 }}
            transition={{ duration: 0.22, ease: "easeOut" }}
            className="shrink-0 overflow-y-auto border-t border-stone-200 bg-stone-50"
            style={{ maxHeight: "58vh" }}
          >
            <div className="px-4 py-3 text-sm">
              <div className="mb-1 flex items-baseline justify-between">
                <h3 className="text-base font-semibold text-stone-800">Villa {selected.id}</h3>
                <span className="text-xs text-stone-500">Terrace {selected.row}</span>
              </div>
              <dl className="grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-stone-600">
                <Row k="Base level" v={`${selected.baseZ.toFixed(2)} m`} />
                <Row k="Storeys" v={`${selected.storeys}`} />
                <Row k="Height" v={`${selected.height.toFixed(2)} m`} />
                <Row
                  k="Footprint"
                  v={`${selected.footprint[0].toFixed(1)} × ${selected.footprint[1].toFixed(1)} m`}
                />
                <Row k="SBUA" v={selected.sbua ? `${selected.sbua.toFixed(2)} m²` : "not in CAD"} />
                <Row
                  k="Floor area"
                  v={`${(selected.footprint[0] * selected.footprint[1]).toFixed(1)} m²`}
                />
              </dl>
              {!selected.sbuaKnown && (
                <p className="mt-2 rounded bg-amber-50 px-2 py-1 text-[11px] leading-snug text-amber-800">
                  SBUA for the B2–B4 / D1–D5 shared type is absent from the drawing set and must
                  come from the developer. Footprint here is derived from plot area.
                </p>
              )}
            </div>
            <FloorDetail />
          </motion.div>
        )}
      </AnimatePresence>
    </aside>
  );
}

/** Bottom sheet under md, fixed left column at md and up. */
function shell(): string {
  return [
    "absolute z-10 flex flex-col overflow-hidden bg-white/95 shadow-lg backdrop-blur",
    // mobile: pinned to the bottom, capped so the canvas keeps most of the screen
    "inset-x-0 bottom-0 max-h-[62vh] rounded-t-xl",
    // desktop: original left column
    "md:inset-x-auto md:bottom-auto md:left-0 md:top-0 md:m-4 md:max-h-[calc(100vh-2rem)] md:w-80 md:rounded-lg",
  ].join(" ");
}

function Row({ k, v }: { k: string; v: string }) {
  return (
    <>
      <dt className="text-stone-500">{k}</dt>
      <dd className="text-right font-medium tabular-nums text-stone-800">{v}</dd>
    </>
  );
}

function chip(active: boolean): string {
  return [
    "rounded px-2 py-1 text-xs font-medium transition-colors",
    active ? "bg-blue-700 text-white" : "bg-stone-100 text-stone-600 hover:bg-stone-200",
  ].join(" ");
}
