# Casa Altinho — Web Runtime

Next.js 15 + React 19 + React Three Fiber. Renders the CAD-derived digital twin:
terraced terrain, 19 villa masses, roads, retaining walls and 194 palms, with an
interactive master plan.

**Status: built, typechecked and verified running in a browser.**

---

## Running it

Node lives in `~/.local/node` (user install, no admin required). Add it to PATH:

```bash
export PATH="$HOME/.local/node/bin:$PATH"
```

To make that permanent, append the same line to `~/.zshrc`.

```bash
cd "/Users/vijeethrao/Documents/Vishal/Projects/Casa Altinho/web"
npm run dev        # http://localhost:3000
npm run build      # production build
npm run typecheck  # tsc --noEmit
```

`./dev.sh` does the PATH export and starts the dev server in one step.

---

## Verified

| Check | Result |
|---|---|
| `tsc --noEmit` | exit 0, no errors |
| `next build` | compiled in 3.5 s, 144 kB first-load JS |
| Data fetch | all 4 JSON files 200 OK |
| Model fetch | `casa-altinho-materials.glb` 200 OK (634 kB) |
| Scene render | terraced site, materials, 194 palms |
| Selection | click → 3D highlight → camera flight → detail panel |
| Data integrity | E1 shows SBUA 631.64 m², base 26.69 m — matches CAD/brochure |

---

## Architecture

```
app/
  layout.tsx          shell + metadata
  page.tsx            data load, dynamic (ssr:false) Scene import
components/
  Scene.tsx           Canvas, lighting, fog, tone mapping, OrbitControls
  SiteModel.tsx       GLB load; per-node material clone; selection highlight
  VillaMarkers.tsx    Html labels above each villa, click/hover
  CameraRig.tsx       eased camera transitions, FOV-derived framing distance
  MasterPlanPanel.tsx unit list by terrace, row filter, SBUA filter, detail
lib/
  data.ts             fetch + merge schedule × massing → Villa[]
  store.ts            zustand state, filter helpers
types/casa.ts         types mirroring the Stage 0–5 JSON deliverables
public/
  models/casa-altinho-materials.glb
  data/{unit-schedule,massing,terraced,design-reference,materials}.json
```

**Coordinate frame:** metres, Y-up, −Z north. A villa at CAD `(x_m, y_m)` with base
elevation `z` sits at three.js `[x_m, z, -y_m]`. Handled once in `lib/data.ts`.

---

## Decisions worth knowing

**No `<Environment preset>`.** drei's `Environment` fetches an HDRI from a CDN. It
suspended the Suspense boundary indefinitely and blanked the entire scene while the
GLB had already loaded 200 OK — a silent failure with nothing in the console. The
hemisphere + directional pair reproduces the design reference's warm-key / cool-fill
split with no external asset.

**Lighting follows `DAY_GROUND_MIDMORNING`** from `design-reference.json`: ~5600 K
key, cooler sky fill, ACES tone mapping at 1.15 exposure, soft short shadows.

**Camera framing is derived, not hard-coded.** Distance comes from the building
diagonal and the camera FOV, so it frames E1 (631 m², the largest type) and a B/D
unit equally well. Transitions are eased frame-rate independently and never roll —
the reference renders all have parallel verticals.

**Materials are per-node clones**, so selection highlighting is local rather than
bleeding across every mesh sharing a glTF material.

**Unknown SBUA is surfaced, not hidden.** The 8 B2–B4 / D1–D5 units show "SBUA n/a"
in the list and an amber note in the detail panel explaining the figure is absent
from the drawing set. A filter toggles to only units with verified SBUA.

---

## Phase 6 — delivered

### Compression

| | Size |
|---|---:|
| Original (palms embedded) | 634 kB |
| Palms split out | 316 kB |
| **Draco** | **58 kB** |
| meshopt (compared, not used) | 86 kB |

**91% reduction.** Draco beat meshopt on this geometry so it ships. The decoder is
served from `/public/draco`, **not** drei's default CDN path — a CDN fetch there would
suspend the Suspense boundary offline and blank the scene, the same failure mode
`<Environment preset>` caused.

KTX2 is **not applicable**: the design reference specifies material *values*
(colour/roughness/metalness), not texture images, so there are no textures to compress.
It becomes relevant when real textures arrive.

### Instancing

194 palms went from **388 individual meshes to 2 InstancedMeshes**. Site model dropped
from 442 geometries to 54.

Measured on this machine (1616×1852, DPR 2):

| | median FPS | p95 FPS |
|---|---:|---:|
| Before | 120.5 | 108.7 |
| After | 120.5 | 114.9 |

Desktop was already unconstrained, so the median did not move — the p95 improved and
386 draw calls disappeared. **The win is mobile headroom, not desktop frame rate**, and
it is worth being precise about that rather than claiming a speed-up that is not there.

Palms carry deterministic per-instance height and rotation variation so the grove does
not look stamped.

### Lighting — 4 presets

Transcribed from `design-reference.json` → `lighting_setups`, in `lib/lighting.ts`:

| Preset | Reference | Grounded |
|---|---|---|
| Day | `DAY_GROUND_MIDMORNING` | yes |
| Golden hour | `GOLDEN_HOUR_INTERSTITIAL` | **no — authored** |
| Dusk | `DUSK_BLUEHOUR_GROUND` | yes |
| Night | `NIGHT_AERIAL_BLUEHOUR` | yes |

Golden hour is marked with an amber dot in the UI and an explicit warning, because the
reference records that no render supports it — day frames solve to 40–75° elevation and
dusk to −2 to −8°, with nothing in between.

Dusk and night add **warm 2800 K emissive on the villa masses**, standing in for lit
interiors. Without them the frame read as *dark* rather than *evening* — exactly the
failure the reference warns about: "Keep the bands separate or the frame reads 'dark'
rather than 'evening'."

### Guided tour — 18 shots

The reference's shot list is prose ("approximately 32 mm elevated exterior at 8-9 m",
"−35 deg downward"), so `lib/tour.ts` parses height and pitch into real keyframes against
the site geometry. Shots that name a villa target that villa; the rest frame the site,
orbiting by golden angle so consecutive shots do not stack. Shots auto-advance on their
stated duration, and a caption shows the chapter, name and reference note. Where a shot's
height had to be inferred rather than read, the caption says so.

---

## Phase 7 — mobile + tests

### Mobile was broken; now fixed

Verified at 375x812: two fixed-width panels (320 px + 288 px) overlapped each other
and **fully occluded the canvas**. Nothing of the 3D view was reachable.

Now responsive:
- **Mobile** — the unit list is a bottom sheet capped at 62 vh with a Units/Hide toggle;
  the view controls collapse behind a View button. Selecting a villa auto-collapses the
  list so the detail block is visible rather than buried.
- **Desktop (md and up)** — unchanged left column and right control stack.

Verified after the fix: sheet expands to 503 px of an 812 px viewport, canvas keeps the
top, all terrace data readable.

### Tests — 35, all passing

`npm test` (vitest). These assert against the **shipped JSON**, not mocks, because the
recurring failure mode on this project was data silently changing meaning:

| Suite | What it guards |
|---|---|
| Unit schedule | exactly 19 units, A3/B4/C4/D5/E3 split, every id present once |
| Layout revision | the model is built on `REVISED SITE PLAN 04-11-23`, not the superseded 2022 layout |
| SBUA | all 11 brochure figures to 2 dp; the 8 B/D units stay `null` rather than being invented |
| Terracing | platforms step monotonically A→E; risers sum to the A-to-E fall |
| Retaining walls | every height comes from a real riser, and none is the old 1.8 m placeholder |
| Massing | 4 storeys at 3.15 m; every villa inside the surveyed band; row A level to 5 cm |
| mergeVillas | CAD (x,y) → three.js [x,z,−y]; ghost schedule rows are skipped, not fabricated |
| Design reference | golden hour still marked authored-not-referenced |
| Tour parsing | range midpoints, single values, villa targeting, and the `derived:false` honesty flag |
| Vegetation | 194 placements, every one confidence-tagged |

Several of these encode bugs that actually happened. The layout-revision test would have
caught Stage 2 building on the 2022 plan; the retaining-wall test would have caught the
1.8 m placeholder shipping as if measured.

```bash
npm test          # 35 tests
npm run typecheck # tsc --noEmit
npm run build     # production build
```

---

## Still not built

- Interior views — no interior geometry exists
- Seasonal presets
- Explicit mobile quality tiers (`AdaptiveDpr` is wired; no tiering beyond it)
- CI pipeline — the scripts exist and pass locally, nothing runs them automatically

## Phase 8 — bugs fixed, CI, guards

### Bugs found and fixed

**`npm run lint` was broken.** It ran the deprecated `next lint`, which hung on an
interactive prompt. No ESLint was installed and no config existed — the script claimed
to work and never had. Replaced with ESLint 9 flat config (`eslint.config.mjs`) plus
`next/core-web-vitals` and `next/typescript`. It immediately found **two dead imports**
(`LIGHTING` in SiteModel, `ScheduleUnit` in data.ts) and two anonymous default exports.
All fixed; `npm run lint` is now clean.

**WebGL context loss had no handler.** `THREE.WebGLRenderer: Context Lost` appeared in
the console with nothing listening, which leaves a permanently blank canvas. Browsers
drop the context on GPU reset, driver timeout and — most often — mobile memory pressure,
so this was a real production failure. `ContextGuard` now calls `preventDefault()` on
loss (without it the browser never attempts restoration), rebuilds three's GL state on
`webglcontextrestored`, and `ContextLostBanner` explains the interruption instead of
showing a blank rectangle. Verified by forcing loss via `WEBGL_lose_context`: banner
appears, context restores, scene redraws.

### Correction to an earlier claim

An earlier version of this README blamed "two orphaned dev servers on :3000". **That was
wrong.** `lsof -ti:3000` lists clients holding an open connection as well as the server,
so the second pid was the browser tab. There was only ever one server. The real cause of
the phantom `__webpack_modules__` errors was building while dev was live.

That mattered practically: the first version of `dev.sh` would have `kill -9`'d whatever
`lsof -ti:3000` returned — including the user's browser. Both `dev.sh` and the build
guard now match `-sTCP:LISTEN` only.

### Guards

- `dev.sh` — puts Node on PATH, stops a genuinely stale **listening** server, starts one dev server
- `npm run prebuild` — refuses to build while a dev server is listening, with the fix in the message
- `npm run verify` — typecheck → lint → test in one command

### CI

`.github/workflows/ci.yml` runs two jobs:

- **verify** — install, typecheck, lint, 35 tests, production build
- **data** — `scripts/verify_data.py`, 64 assertions over the deliverable JSON, with no
  Node toolchain, so the CAD-derived data is guarded independently of the web app

The project is not currently a git repository, so nothing runs this yet. `git init` and
push to enable it.

## Known data gaps

Villa footprints are fitted rectangles, not traced outlines — see
`_stage0/stage4/FOOTPRINTS_FINDING.md`. SBUA for 8 units is absent from the CAD and
must come from the developer.
