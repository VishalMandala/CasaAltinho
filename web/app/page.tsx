"use client";

import { useEffect } from "react";
import dynamic from "next/dynamic";
import { useProgress } from "@react-three/drei";
import { loadCasaData } from "@/lib/data";
import { useCasa } from "@/lib/store";
import { MasterPlanPanel } from "@/components/MasterPlanPanel";
import { ControlBar } from "@/components/ControlBar";
import { ContextLostBanner } from "@/components/ContextLostBanner";
import { Loader } from "@/components/Loader";
import { NoWebGL } from "@/components/NoWebGL";

// WebGL canvas is client-only; no SSR pass.
const Scene = dynamic(() => import("@/components/Scene").then((m) => m.Scene), { ssr: false });

export default function Page() {
  const setData = useCasa((s) => s.setData);
  const setError = useCasa((s) => s.setError);

  // drei's loading store is fed by three's DefaultLoadingManager and is readable
  // outside the Canvas, so the loader can sit above the 3D tree rather than inside it
  const { progress, active } = useProgress();

  useEffect(() => {
    let cancelled = false;
    loadCasaData()
      .then((d) => {
        if (!cancelled) setData(d);
      })
      .catch((e: unknown) => {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      });
    return () => {
      cancelled = true;
    };
  }, [setData, setError]);

  return (
    <NoWebGL>
      <main className="relative h-full w-full">
        <Scene />
        <MasterPlanPanel />
        <ControlBar />
        <ContextLostBanner />
        <Loader progress={progress} active={active} />
      </main>
    </NoWebGL>
  );
}
