"use client";

import { useMemo } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { useCasa } from "@/lib/store";
import { LIGHTING, LIGHTING_ORDER } from "@/lib/lighting";
import { buildTour } from "@/lib/tour";

export function ControlBar() {
  const data = useCasa((s) => s.data);
  const lighting = useCasa((s) => s.lighting);
  const setLighting = useCasa((s) => s.setLighting);
  const tourActive = useCasa((s) => s.tourActive);
  const tourIndex = useCasa((s) => s.tourIndex);
  const startTour = useCasa((s) => s.startTour);
  const stopTour = useCasa((s) => s.stopTour);
  const nextShot = useCasa((s) => s.nextShot);
  const prevShot = useCasa((s) => s.prevShot);
  const showLow = useCasa((s) => s.showLowConfidencePlanting);
  const toggleLow = useCasa((s) => s.toggleLowConfidencePlanting);
  const controlsOpen = useCasa((s) => s.controlsOpen);
  const toggleControls = useCasa((s) => s.toggleControls);

  const tour = useMemo(
    () => (data ? buildTour(data.design.camera_shot_list, data.villas, data.massing) : []),
    [data],
  );

  if (!data) return null;
  const preset = LIGHTING[lighting];
  const shot = tour.length ? tour[tourIndex % tour.length] : null;
  const lowCount = data.palms.palms.filter((p) => p.confidence === "low").length;

  return (
    <>
      {/* mobile trigger — the desktop panel is always visible */}
      <button
        type="button"
        onClick={toggleControls}
        className="pointer-events-auto absolute right-3 top-3 z-20 rounded-lg bg-white/95 px-3 py-2 text-xs font-medium text-stone-700 shadow-lg backdrop-blur md:hidden"
        aria-expanded={controlsOpen}
      >
        {controlsOpen ? "Close" : "View"}
      </button>

      <div
        className={[
          "pointer-events-none absolute z-10 flex flex-col gap-3",
          "inset-x-3 top-14 md:inset-x-auto md:right-0 md:top-0 md:m-4 md:w-72",
          controlsOpen ? "" : "hidden md:flex",
        ].join(" ")}
      >
        {/* lighting */}
        <section className="pointer-events-auto rounded-lg bg-white/95 p-3 shadow-lg backdrop-blur">
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-stone-500">
            Lighting
          </h2>
          <div className="grid grid-cols-2 gap-1">
            {LIGHTING_ORDER.map((k) => {
              const p = LIGHTING[k];
              return (
                <button
                  key={k}
                  type="button"
                  onClick={() => setLighting(k)}
                  className={[
                    "relative rounded px-2 py-1.5 text-xs font-medium transition-colors",
                    lighting === k
                      ? "bg-blue-700 text-white"
                      : "bg-stone-100 text-stone-700 hover:bg-stone-200",
                  ].join(" ")}
                  title={p.referenceName}
                >
                  {p.label}
                  {!p.grounded && (
                    <span
                      className="absolute right-1 top-0.5 text-[10px] leading-none text-amber-500"
                      title="Authored, not derived from any reference render"
                    >
                      ●
                    </span>
                  )}
                </button>
              );
            })}
          </div>
          <p className="mt-2 text-[11px] leading-snug text-stone-500">
            <span className="font-mono text-[10px] text-stone-400">{preset.referenceName}</span>
            <br />
            {preset.note}
          </p>
          {!preset.grounded && (
            <p className="mt-1 rounded bg-amber-50 px-2 py-1 text-[11px] leading-snug text-amber-800">
              Not supported by any render in the set — a design proposal requiring sign-off.
            </p>
          )}
        </section>

        {/* tour */}
        <section className="pointer-events-auto rounded-lg bg-white/95 p-3 shadow-lg backdrop-blur">
          <div className="mb-2 flex items-center justify-between">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-stone-500">
              Guided tour
            </h2>
            <span className="text-[11px] tabular-nums text-stone-400">
              {tour.length} shots
            </span>
          </div>
          {!tourActive ? (
            <button
              type="button"
              onClick={startTour}
              disabled={tour.length === 0}
              className="w-full rounded bg-blue-700 px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-800 disabled:opacity-40"
            >
              Start tour
            </button>
          ) : (
            <div className="flex items-center gap-1">
              <button type="button" onClick={prevShot} className={ctl()} aria-label="Previous shot">
                ‹
              </button>
              <button
                type="button"
                onClick={stopTour}
                className="flex-1 rounded bg-stone-800 px-2 py-1.5 text-xs font-medium text-white hover:bg-stone-900"
              >
                Stop
              </button>
              <button type="button" onClick={nextShot} className={ctl()} aria-label="Next shot">
                ›
              </button>
            </div>
          )}
        </section>

        {/* planting */}
        <section className="pointer-events-auto rounded-lg bg-white/95 p-3 shadow-lg backdrop-blur">
          <h2 className="mb-2 text-xs font-semibold uppercase tracking-wider text-stone-500">
            Planting
          </h2>
          <label className="flex cursor-pointer items-center gap-2 text-xs text-stone-600">
            <input type="checkbox" checked={showLow} onChange={toggleLow} />
            Show low-confidence palms
            <span className="ml-auto tabular-nums text-stone-400">{lowCount}</span>
          </label>
          <p className="mt-1.5 text-[11px] leading-snug text-stone-500">
            {data.palms.count} palms transferred from the superseded 2022 layout
            (registration RMS {data.palms.registration?.rms_m ?? "—"} m). Confidence is
            per-palm from its nearest villa&apos;s measured residual.
          </p>
        </section>
      </div>

      {/* shot caption */}
      <AnimatePresence>
        {tourActive && shot && (
          <motion.div
            key={shot.index}
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.35, ease: "easeOut" }}
            className="pointer-events-none absolute bottom-24 left-1/2 z-10 w-[min(46rem,calc(100vw-1.5rem))] -translate-x-1/2 rounded-lg bg-stone-900/85 px-4 py-3 text-white shadow-xl backdrop-blur md:bottom-6 md:px-5"
          >
            <div className="flex items-baseline justify-between gap-4">
              <h3 className="text-sm font-semibold tracking-wide">{shot.chapter}</h3>
              <span className="shrink-0 text-[11px] tabular-nums text-white/60">
                {shot.index + 1} / {tour.length} · {shot.durationS}s
                {!shot.derived && " · height inferred"}
              </span>
            </div>
            {shot.name && <p className="mt-0.5 text-xs text-white/80">{shot.name}</p>}
            {shot.notes && (
              <p className="mt-1 line-clamp-2 text-[11px] leading-snug text-white/60">
                {shot.notes}
              </p>
            )}
          </motion.div>
        )}
      </AnimatePresence>
    </>
  );
}

function ctl(): string {
  return "rounded bg-stone-100 px-3 py-1.5 text-sm font-medium text-stone-700 hover:bg-stone-200";
}
