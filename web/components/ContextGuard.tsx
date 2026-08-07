"use client";

import { useEffect } from "react";
import { useThree } from "@react-three/fiber";
import { useCasa } from "@/lib/store";

/**
 * WebGL context loss recovery.
 *
 * `THREE.WebGLRenderer: Context Lost` was observed in the console with no handler
 * attached, which leaves a permanently blank canvas. Browsers drop the context on
 * GPU reset, driver timeout, tab backgrounding and — most commonly — mobile memory
 * pressure, so this is a real production failure, not a dev-only artefact.
 *
 * Default browser behaviour is to NOT attempt restoration. Calling preventDefault
 * on the loss event is what makes the browser fire `webglcontextrestored`.
 */
export function ContextGuard() {
  const gl = useThree((s) => s.gl);
  const invalidate = useThree((s) => s.invalidate);
  const setContextLost = useCasa((s) => s.setContextLost);

  useEffect(() => {
    const canvas = gl.domElement;

    const onLost = (e: Event) => {
      // required, otherwise the browser will never try to restore
      e.preventDefault();
      setContextLost(true);
    };

    const onRestored = () => {
      setContextLost(false);
      // three needs its GL state rebuilt before anything will draw again
      try {
        gl.resetState();
      } catch {
        /* older three builds lack resetState; the re-render below still helps */
      }
      invalidate();
    };

    canvas.addEventListener("webglcontextlost", onLost as EventListener, false);
    canvas.addEventListener("webglcontextrestored", onRestored as EventListener, false);
    return () => {
      canvas.removeEventListener("webglcontextlost", onLost as EventListener);
      canvas.removeEventListener("webglcontextrestored", onRestored as EventListener);
    };
  }, [gl, invalidate, setContextLost]);

  return null;
}
