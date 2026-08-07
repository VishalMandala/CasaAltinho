"use client";

import { Suspense, useEffect, useRef } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import { OrbitControls, Sky, AdaptiveDpr, Preload } from "@react-three/drei";
import type { OrbitControls as OrbitControlsImpl } from "three-stdlib";
import { ACESFilmicToneMapping } from "three";
import { SiteModel } from "@/components/SiteModel";
import { VillaMarkers } from "@/components/VillaMarkers";
import { CameraRig } from "@/components/CameraRig";
import { ContextGuard } from "@/components/ContextGuard";
import { Interiors } from "@/components/Interiors";
import { Furnishings } from "@/components/Furnishings";
import { FloorBand } from "@/components/FloorBand";
import { useCasa } from "@/lib/store";
import { LIGHTING } from "@/lib/lighting";

export function Scene() {
  const controls = useRef<OrbitControlsImpl | null>(null);
  const select = useCasa((s) => s.select);
  const lightingKey = useCasa((s) => s.lighting);
  const preset = LIGHTING[lightingKey];

  return (
    <Canvas
      shadows
      dpr={[1, 2]}
      camera={{ position: [150, 135, 175], fov: 38, near: 0.5, far: 3000 }}
      gl={{ antialias: true, toneMapping: ACESFilmicToneMapping }}
      onPointerMissed={() => select(null)}
    >
      <ToneExposure value={preset.exposure} />
      <color attach="background" args={[preset.background]} />
      <fogExp2 attach="fog" args={[preset.fogColor, preset.fogDensity]} />

      <hemisphereLight
        args={[preset.skyTop, preset.skyBottom, preset.hemiIntensity]}
      />
      <directionalLight
        position={preset.sunPosition}
        intensity={preset.sunIntensity}
        color={preset.sunColor}
        castShadow
        shadow-mapSize={[2048, 2048]}
        shadow-camera-left={-180}
        shadow-camera-right={180}
        shadow-camera-top={180}
        shadow-camera-bottom={-180}
        shadow-camera-near={1}
        shadow-camera-far={520}
        shadow-bias={-0.0008}
        shadow-normalBias={0.5}
      />

      {preset.sky && (
        <Sky
          sunPosition={preset.sunPosition}
          turbidity={preset.sky.turbidity}
          rayleigh={preset.sky.rayleigh}
        />
      )}

      {/* No drei <Environment preset>: it fetches an HDRI from a CDN, which suspends
          this boundary indefinitely offline and blanks the whole scene. */}
      <Suspense fallback={null}>
        <SiteModel />
        <VillaMarkers />
        <FloorBand />
        <Interiors />
        <Furnishings />
        <Preload all />
      </Suspense>

      <ContextGuard />
      <CameraRig controls={controls} />
      <OrbitControls
        ref={controls}
        makeDefault
        enableDamping
        dampingFactor={0.08}
        minDistance={18}
        maxDistance={620}
        maxPolarAngle={Math.PI / 2.15}
        target={[95, 38, -125]}
      />
      <AdaptiveDpr pixelated />
    </Canvas>
  );
}

/** Tone-mapping exposure is a renderer property, not a declarative prop, so it
 *  has to be assigned imperatively when the lighting preset changes. */
function ToneExposure({ value }: { value: number }) {
  const gl = useThree((s) => s.gl);
  useEffect(() => {
    gl.toneMappingExposure = value;
  }, [gl, value]);
  return null;
}
