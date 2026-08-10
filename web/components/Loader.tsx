"use client";

import { useEffect, useRef, useState } from "react";

/**
 * Loading experience (brief §12).
 *
 * Not a spinner. The site is a terraced hillside of five rows, so the loader draws
 * exactly that: five bars filling bottom-up as terraces A through E, which means the
 * first thing a buyer sees already describes the product.
 *
 * Progress is driven by drei's useProgress, but the bar is smoothed and never allowed
 * to run backwards. Raw glTF progress jumps around as each asset registers, and a bar
 * that stutters or reverses reads as broken software — on a sales-office phone that is
 * the first impression.
 *
 * Held on screen for a moment after 100% so the fade is a transition rather than a
 * flicker, then unmounted entirely so it costs nothing during the session.
 */
const TERRACES = ["A", "B", "C", "D", "E"] as const;

export function Loader({ progress, active }: { progress: number; active: boolean }) {
  const [shown, setShown] = useState(0);
  const [gone, setGone] = useState(false);
  const raf = useRef<number | null>(null);
  const peak = useRef(0);

  useEffect(() => {
    const tick = () => {
      // monotonic: glTF progress can report a lower total as new assets register
      peak.current = Math.max(peak.current, progress);
      setShown((s) => s + (peak.current - s) * 0.08);
      raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => {
      if (raf.current !== null) cancelAnimationFrame(raf.current);
    };
  }, [progress]);

  useEffect(() => {
    if (active || shown < 99.5) return;
    const t = setTimeout(() => setGone(true), 620);
    return () => clearTimeout(t);
  }, [active, shown]);

  if (gone) return null;

  const done = !active && shown >= 99.5;
  const pct = Math.min(100, Math.round(shown));

  return (
    <div
      role="status"
      aria-live="polite"
      aria-label={`Loading Casa Altinho, ${pct} percent`}
      className={`pointer-events-none fixed inset-0 z-50 flex flex-col items-center
                  justify-center bg-[#EDEFF2] transition-opacity duration-500
                  ${done ? "opacity-0" : "opacity-100"}`}
    >
      <div className="flex flex-col items-center gap-8 px-6">
        <div className="text-center">
          <h1 className="text-2xl font-semibold tracking-[0.2em] text-neutral-800">
            CASA ALTINHO
          </h1>
          <p className="mt-2 text-xs tracking-wide text-neutral-500">
            19 villas · Nerul, North Goa
          </p>
        </div>

        {/* five terraces, filling bottom-up as the site itself steps down the hill */}
        <div className="flex h-24 items-end gap-2" aria-hidden="true">
          {TERRACES.map((t, i) => {
            // each terrace owns a 20% band of the bar
            const band = (i + 1) * 20;
            const local = Math.max(0, Math.min(1, (shown - i * 20) / 20));
            return (
              <div key={t} className="flex flex-col items-center gap-2">
                <div className="relative h-16 w-6 overflow-hidden rounded-sm bg-neutral-300/60">
                  <div
                    className="absolute bottom-0 w-full bg-[#2C4A7C] transition-[height] duration-200 ease-out"
                    style={{ height: `${local * 100}%` }}
                  />
                </div>
                <span
                  className={`text-[10px] font-medium tracking-wider transition-colors
                              ${shown >= band ? "text-neutral-700" : "text-neutral-400"}`}
                >
                  {t}
                </span>
              </div>
            );
          })}
        </div>

        <p className="font-mono text-xs tabular-nums text-neutral-500">
          {pct.toString().padStart(3, " ")}%
        </p>
      </div>
    </div>
  );
}
