"use client";

import { useCasa } from "@/lib/store";

/** Shown while the WebGL context is gone, so the user sees a cause and a fix
 *  instead of a blank rectangle. */
export function ContextLostBanner() {
  const lost = useCasa((s) => s.contextLost);
  if (!lost) return null;
  return (
    <div className="pointer-events-none absolute inset-0 z-30 flex items-center justify-center bg-stone-900/55 backdrop-blur-sm">
      <div className="pointer-events-auto mx-4 max-w-sm rounded-lg bg-white p-5 text-center shadow-xl">
        <h2 className="text-base font-semibold text-stone-800">3D view interrupted</h2>
        <p className="mt-1.5 text-sm leading-snug text-stone-600">
          The browser released the graphics context — usually memory pressure or a GPU
          reset. Recovery is automatic; if the view stays blank, reload the page.
        </p>
        <button
          type="button"
          onClick={() => window.location.reload()}
          className="mt-3 rounded bg-blue-700 px-4 py-2 text-sm font-medium text-white hover:bg-blue-800"
        >
          Reload
        </button>
      </div>
    </div>
  );
}
