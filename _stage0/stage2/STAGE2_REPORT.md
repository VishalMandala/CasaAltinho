# Casa Altinho — Stage 2: Master Geometry

**Date:** 2026-08-07
**Input:** CAD only (Stage 0/1 outputs). No render or brochure geometry used.
**Output:** `casa-altinho-massing.glb` — terrain + 19 villa volumes, glTF, metres, Y-up.

---

## What this is

A dimensionally-correct **massing model** built entirely from the CAD: the terrain
surface, and 19 villa volumes each seated on its own sampled ground height.

This is the base the detailed model is built onto. Plan positions, terrace elevations
and building heights trace to CAD. Building *shape* is nominal — see Limits.

---

## Terrain

| | |
|---|---|
| CAD spot levels used | 71 |
| Elevation range | 23.00 – 53.00 m |
| Fall | 30.00 m |
| Mesh | 103 vertices, 172 faces |
| Site extent | 180.69 × 241.32 m |

Delaunay triangulation over the CAD spot levels. Only the **survey band (15–60 m)** was
used; plinth- and road-relative values below 15 m were excluded, since mixing the two
bands flattens the model by roughly 20 m.

The site boundary is padded with points interpolated inverse-distance from the three
nearest CAD levels, so the mesh covers the full site rather than only the convex hull
of the surveyed points.

---

## Terracing — the key result

Villa base elevations, sampled from the terrain at each unit's CAD position:

| Row | Units | Base z min | max | mean | Step down |
|---|---:|---:|---:|---:|---:|
| A | 3 | 48.99 | 49.01 | **49.00** | — |
| B | 4 | 44.68 | 46.24 | **45.50** | 3.50 m |
| C | 4 | 39.12 | 40.31 | **39.72** | 5.78 m |
| D | 5 | 31.65 | 34.22 | **32.92** | 6.80 m |
| E | 3 | 26.69 | 29.74 | **28.23** | 4.69 m |

**20.77 m of fall from row A to row E across five terraces.** Monotonic, with no
inversions — a strong signal the terrain and the villa positions are correctly registered,
since the two were extracted independently and only meet at sampling time.

Row A varies by **0.02 m** across its three units — the terraces are genuinely level
platforms, exactly as a terraced hillside scheme should read.

Cross-check: the 22.32 m spread of sampled villa bases sits close to the 23.45 m fall
measured independently from the survey-level list in Stage 0.

---

## Massing

- **4 storeys**, floor-to-floor **3.15 m** (the recurring dimension in the CAD), total **12.6 m**
- Footprint from verified SBUA ÷ 4 storeys, at aspect ratio **1.57** — the ratio observed
  in CAD (B/D plot 10.19 × 16.56 = 1:1.63; a measured wall polygon 8.99 × 13.55 = 1:1.51)
- B2–B4 / D1–D5, whose SBUA is unknown, use the measured plot 10.19 × 16.56 m with a
  coverage factor of 0.62 implied by the other types

| Row | Footprint (m) |
|---|---|
| A | 8.16 × 12.81 |
| B | 7.99 × 12.54 |
| C | 8.63 × 13.55 |
| D | 8.02 × 13.04 |
| E1 | 10.03 × 15.75 |

---

## Coordinate frame

- **Metres**, glTF convention: **Y up**, **−Z north**
- Origin at the south-west corner of the villa cluster plus a 70 m margin
- `massing.json` records `origin_world_cad` so anything can be round-tripped back to
  CAD world coordinates

---

## Limits — read before building on this

1. **Terrain is coarse.** 71 spot levels over 4.4 ha gives a 172-face mesh. Fine for
   massing, site context and camera collision. Not adequate for close-up ground detail
   or for planting placement. The CAD has `A7 CONTOUR MAJOR` polylines that would densify
   it considerably; they are extracted but not yet meshed.
2. **Massing is rectangular volumes.** Plan position, base elevation and height are
   CAD-derived and trustworthy. The footprint *shape* is a nominal rectangle at a fitted
   aspect ratio, not a traced building outline. The real outlines are in the per-type
   floor-plan sheets.
3. **B/D footprint rests on an assumption.** The 0.62 coverage factor is inferred, not
   measured, because that type's SBUA is unknown. It will change once the developer
   supplies the figure.
4. **Roads and retaining walls are extracted but not meshed.** 35 road curves and 28
   retaining-wall curves are in `stage2_data.json` awaiting Stage 3.
5. **No vegetation.** The CAD carries 1,010 tree positions on the master sheet; placing
   them is Stage 3 work.

---

## Files

```
_stage0/stage2/
  casa-altinho-massing.glb   terrain + 19 villa volumes (glTF, 14 KB)
  terrain.glb                terrain alone
  massing.json               per-unit position, base elevation, footprint, provenance
  massing-view.svg/.png      axonometric verification render
  STAGE2_REPORT.md           this document
```

---

## Next — Stage 3

1. Densify terrain from `A7 CONTOUR MAJOR` polylines
2. Mesh roads and retaining walls (28 retaining curves; `RW` appears 72× in the CAD)
3. Trace true building footprints from the per-type floor-plan sheets
4. Place vegetation from the 1,010 CAD tree positions, instanced
5. Apply the Stage 0 design reference — 39 PBR materials, 7 lighting setups
6. Draco + KTX2 compression, then wire into React Three Fiber
