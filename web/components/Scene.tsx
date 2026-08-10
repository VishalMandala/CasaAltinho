"use client";

import { Suspense, useEffect, useRef, useState } from "react";
import { Canvas, useThree } from "@react-three/fiber";
import {
  OrbitControls,
  Sky,
  AdaptiveDpr,
  Preload,
  Environment,
} from "@react-three/drei";
import { EffectComposer, N8AO, Bloom, SMAA } from "@react-three/postprocessing";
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
import { CAMERA, ASSETS, ENV_INTENSITY } from "@/lib/config";
import { detectTier, settingsFor, prefersReducedMotion } from "@/lib/quality";

export function Scene() {
  const controls = useRef<OrbitControlsImpl | null>(null);
  const select = useCasa((s) => s.select);
  const lightingKey = useCasa((s) => s.lighting);
  const preset = LIGHTING[lightingKey];

  // Quality is chosen once on mount from device hints (brief §23). Reduced motion
  // (§20) additionally disables camera damping so nothing glides on its own.
  const [q] = useState(() => settingsFor(detectTier()));
  const [reduced] = useState(() => prefersReducedMotion());

  return (
    <Canvas
      shadows={q.shadows}
      dpr={q.dpr}
      camera={{ ...CAMERA.initial, position: [...CAMERA.initial.position] }}
      /* antialias MUST be false while an EffectComposer is mounted. With it true the
         default framebuffer is itself multisampled, and the composer's resolve blit
         then reads and writes the same depth-stencil image every frame:
           GL_INVALID_OPERATION: glBlitFramebuffer: Read and write depth stencil
           attachments cannot be the same image
         Verified by bisection: the error persists with N8AO removed and disappears
         only when the composer is unmounted. MSAA is supplied by the composer's own
         `multisampling` instead. */
      gl={{ antialias: false, toneMapping: ACESFilmicToneMapping }}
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
        castShadow={q.shadows}
        shadow-mapSize={[q.shadowMapSize, q.shadowMapSize]}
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

      <Suspense fallback={null}>
        {/* Image-based lighting from a LOCAL CC0 sky (Poly Haven, 1.1 MB).
            drei's <Environment preset="..."> was removed earlier because it fetches
            from a CDN and suspends this boundary forever when that fetch fails,
            blanking the scene with no console error. A file under /public has no
            such failure mode. `background={false}` keeps the existing <Sky> and fog
            as the visible backdrop — this is here to light and reflect, not to be
            seen, which is why a "pure sky" with no ground was chosen.

            environmentIntensity is deliberately LOW. The four lighting presets already
            balance a hemisphere and a sun per mood; an environment map at the default
            intensity of 1.0 stacks a whole extra ambient term on top and blows the
            villas to white. What this map is worth here is specular reflection and
            directional colour in the ambient, not raw illumination. */}
        {q.environment && (
          <Environment
            files={ASSETS.hdri}
            background={false}
            environmentIntensity={ENV_INTENSITY}
          />
        )}
        <SiteModel />
        <VillaMarkers />
        <FloorBand />
        <Interiors />
        <Furnishings />
        <Preload all />
      </Suspense>
      {/* Post-processing is DISABLED pending a fix — see PostFX below. */}
      {/* <_PostFX enabled={preset.grounded} /> */}

      <ContextGuard />
      <CameraRig controls={controls} />
      <OrbitControls
        ref={controls}
        makeDefault
        enableDamping={!reduced}
        dampingFactor={CAMERA.damping}
        minDistance={CAMERA.minDistance}
        maxDistance={CAMERA.maxDistance}
        maxPolarAngle={CAMERA.maxPolarAngle}
        target={[...CAMERA.target]}
      />
      <AdaptiveDpr pixelated />
    </Canvas>
  );
}

/**
 * Ambient occlusion and bloom. NOT MOUNTED — see the warning below.
 *
 * KNOWN ISSUE: mounting EffectComposer in this scene throws, every frame,
 *   GL_INVALID_OPERATION: glBlitFramebuffer: Read and write depth stencil
 *   attachments cannot be the same image
 * Bisected against a live context by polling gl.getError() across frames:
 *   antialias:true  + multisampling:0 + SMAA   -> error
 *   antialias:true  + multisampling:4          -> error
 *   antialias:true  + multisampling:4, no N8AO -> error
 *   antialias:false + multisampling:4          -> error
 *   antialias:false + multisampling:0 + SMAA   -> error
 *   composer unmounted                         -> CLEAN (gl.getError() == 0)
 * So it is the composer in this scene, not a particular effect or AA setting.
 * Remaining suspects, untested: <Sky/>, the shadow map, fogExp2, <AdaptiveDpr/>.
 * The image-based lighting is unaffected and stays on — it was verified clean in
 * the same run.
 *
 * AO is what sells scale on a massing model: without it every wall meets the ground
 * with the same flat value and the eye reads cardboard. N8AO is used rather than the
 * stock SSAO effect because it does not need a normal pass, and this scene's GLBs
 * ship no normals — the glTF spec says derive them flat, which SSAO cannot use.
 *
 * Disabled on the ungrounded lighting presets (the aerial/dusk setups where the
 * villas float against a gradient); AO against no ground plane just darkens edges.
 */
function _PostFX({ enabled }: { enabled: boolean }) {
  if (!enabled) return null;
  return (
    /* multisampling must be > 0. At 0 the composer and N8AO end up sharing one
       depth-stencil attachment and every frame throws
         GL_INVALID_OPERATION: glBlitFramebuffer: Read and write depth stencil
         attachments cannot be the same image
       which silently drops geometry — the palms disappeared entirely. MSAA also
       replaces SMAA, so that pass is gone rather than stacked on top. */
    <EffectComposer enableNormalPass={false} multisampling={0}>
      <N8AO aoRadius={4.5} intensity={2.2} distanceFalloff={0.8} quality="performance" />
      <Bloom intensity={0.22} luminanceThreshold={0.92} luminanceSmoothing={0.5} mipmapBlur />
      <SMAA />
    </EffectComposer>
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
