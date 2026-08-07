# Casa Altinho — 3D Asset Recovery Request

**Send to:** the visualization studio that produced the November 2022 render package
**Priority:** Blocking. This gates the entire digital twin build.
**Prepared:** 2026-08-06

---

## Why we know the assets exist

The delivered render package contains 15 images, including `Aerial view.tif`,
`Aerial_night.tif`, `Entrance_gate.tif`, `Garden_view.tif`, and per-villa views for
types A, A1, B, E1, E2, E3.

File metadata shows:

| Property | Value |
|---|---|
| Original creation | **2022-11-23, 11:21 IST** |
| Final export | 2022-11-25 |
| Post-production | Adobe Photoshop CC (Windows) |
| Delivered format | TIFF, 3000 × 1688, 16-bit RGB, 300 dpi |

A day/night pair of the same aerial camera, plus consistent lighting and landscaping
across 15 views, can only come from a **single fully-built, lit, and dressed 3D scene**.
We are asking for that scene, not for more images.

---

## What we need (in priority order)

### 1. The native scene files — highest value

Whatever the project was authored in. Most likely 3ds Max, but we can work with any of:

- `.max` (3ds Max) — please state the exact version and renderer
- `.blend` (Blender)
- `.skp` (SketchUp) + the rendering scene
- `.c4d`, `.3dm`, `.rvt`, or `.fbx` working files

**Include the full project folder, not just the scene file.** Specifically:

- Linked/XRef scenes for individual villa types
- The `textures/` or `maps/` folder — scenes break without it
- Any proxy or scatter caches (Forest Pack, RailClone, tyFlow, Scatter)
- Render setup / state files

### 2. Renderer and material data

- Which renderer: **V-Ray, Corona, Arnold, Cycles, or other** — and the version
- V-Ray/Corona material libraries (`.vrmat`, `.mat`, or the material library file)
- HDRI environment maps used for the daylight and night setups
- Any lightmap, irradiance map, or light cache files

### 3. Camera and lighting setup

- Saved camera positions for all 15 delivered views — these are art-directed and
  we want to reproduce them exactly in the web experience
- Sun/sky settings (date, time, latitude/longitude) for the day and night variants
- Artificial lighting rig for `Aerial_night.tif` and `Entrance_gate.tif`

### 4. Vegetation and site assets

- The tree, palm, and shrub library used (species, source — e.g. Maxtree, Evermotion,
  Quixel — and whether licences transfer)
- Terrain mesh for the terraced hillside
- Hardscape: roads, retaining walls, boundary wall, gates, pathways

### 5. Layered post-production files

- The Photoshop `.psd` files behind the 15 TIFFs, with layers intact
- Render element passes if retained (Z-depth, AO, reflection, ID mattes)

---

## Format notes

If the studio is willing to export rather than hand over natives, the following are
acceptable **in addition to** — not instead of — the native scene:

- **USD / USDZ** — strongly preferred interchange format
- **FBX** with embedded media, one file per villa type plus one for the site
- **Alembic** for anything with instanced scatter

Please **do not** send:

- Decimated, welded, or "web-optimised" meshes — we do our own optimisation and need
  full-resolution source
- Baked-down single-mesh exports with collapsed hierarchy
- More rendered images

---

## Practical questions for the studio

1. Is the project still on active storage, or has it been archived to cold/offline media?
2. What is the total size of the project folder?
3. Are any third-party asset licences (vegetation, furniture, materials) non-transferable?
4. Was the model built to real-world scale, and in millimetres or metres?
5. Is the geometry aligned to the same origin as the architect's CAD site plan?
6. Who holds the working files — the studio, or a freelancer who worked on it?

---

## Commercial note

The original engagement almost certainly licensed *images*, not *source assets*.
Expect the studio to treat the scene as its own IP and to quote a release fee.

**Pay it.** Rebuilding this scene from 2D CAD is a multi-month effort covering geometry,
materials, landscaping, and art direction — all of which is already resolved and
approved in these files. Almost any realistic release fee is cheaper than the rebuild,
and the recovered scene also feeds the future VR, mobile, and sales-kiosk builds.

If the studio will not release the scene, the fallback is a full rebuild from the
architect's DWG set, and the project timeline should be re-planned accordingly.

---

## Escalation path if the studio is unreachable

1. Check the developer's own archives — studios routinely deliver a project handover
   drive at close-out
2. Check the architect's office — they often hold a copy of the coordination model
3. Check the marketing agency that produced the brochure — the floor plan graphics on
   brochure pages 9–12 were rendered from the same or a related model
4. Check for a walkthrough or flythrough video, which may have been a separate
   deliverable and would confirm an animated camera rig exists
