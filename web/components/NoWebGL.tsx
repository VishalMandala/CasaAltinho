"use client";

import { useEffect, useState } from "react";
import { hasWebGL } from "@/lib/quality";

/**
 * Fallback for devices that cannot give us a WebGL context (brief §19).
 *
 * The brief's rule is that the fallback must still look intentional and must never
 * show a broken canvas. So this is not an error page — it is the project's own
 * approved 2022 render with the same typography as the live experience, plus the unit
 * schedule as real HTML. A buyer on a locked-down office machine still sees the
 * development and the numbers; they just don't get to orbit it.
 *
 * Detection runs on the client only. hasWebGL() returns true during SSR so the server
 * never renders the fallback into the initial HTML and cause a flash of it on capable
 * devices.
 */
export function NoWebGL({ children }: { children: React.ReactNode }) {
  const [ok, setOk] = useState<boolean | null>(null);

  useEffect(() => {
    setOk(hasWebGL());
  }, []);

  if (ok === null) return null; // first client frame; avoids a fallback flash
  if (ok) return <>{children}</>;

  return (
    <main className="min-h-full bg-[#EDEFF2] px-6 py-12">
      <div className="mx-auto max-w-3xl">
        <header className="mb-8">
          <h1 className="text-2xl font-semibold tracking-[0.2em] text-neutral-800">
            CASA ALTINHO
          </h1>
          <p className="mt-2 text-sm text-neutral-600">
            19 villas · Nerul, North Goa · RERA PRGO05232004
          </p>
        </header>

        {/* Plain <img>, not next/image, on purpose: this is the path for devices that
            already failed a capability check, so the fallback stays as close to static
            HTML as possible rather than adding an optimisation runtime to it. */}
        {/* eslint-disable-next-line @next/next/no-img-element */}
        <img
          src="/plans/hero-fallback.webp"
          alt="Casa Altinho — view of a villa terrace with pool and garden"
          className="mb-8 w-full rounded-lg shadow-sm"
          onError={(e) => {
            // the hero crop is optional; never leave a broken image frame
            (e.currentTarget as HTMLImageElement).style.display = "none";
          }}
        />

        <div className="rounded-lg border border-neutral-200 bg-white/70 p-5">
          <h2 className="text-sm font-semibold tracking-wide text-neutral-800">
            Interactive view unavailable
          </h2>
          <p className="mt-2 text-sm leading-relaxed text-neutral-600">
            This device or browser does not support the 3D graphics the interactive
            model needs. Everything else on this page is complete — the development,
            the terraces and the unit schedule are all below. For the full walkthrough,
            open this page in a recent version of Chrome, Safari, Edge or Firefox on a
            device with hardware graphics enabled.
          </p>
        </div>

        <section className="mt-8">
          <h2 className="mb-3 text-xs font-semibold tracking-[0.15em] text-neutral-500">
            TERRACES
          </h2>
          <dl className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm sm:grid-cols-3">
            {[
              ["Terrace A", "3 units", "49.00 m"],
              ["Terrace B", "4 units", "45.50 m"],
              ["Terrace C", "4 units", "39.72 m"],
              ["Terrace D", "5 units", "32.92 m"],
              ["Terrace E", "3 units", "28.23 m"],
            ].map(([name, units, level]) => (
              <div key={name} className="border-t border-neutral-200 pt-2">
                <dt className="font-medium text-neutral-800">{name}</dt>
                <dd className="text-neutral-500">
                  {units} · base {level}
                </dd>
              </div>
            ))}
          </dl>
        </section>
      </div>
    </main>
  );
}
