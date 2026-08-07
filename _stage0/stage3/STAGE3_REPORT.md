# Casa Altinho — Stage 3: Site Works

**Date:** 2026-08-07
**Output:** `casa-altinho-site.glb` — densified terrain, roads, retaining walls, 19 villas.

---

## 1. CORRECTION — Stage 2 was built on a superseded layout

Verification before starting Stage 3 caught a significant error, now fixed.

`SITE PLAN FOR 3D 16-02-24` contains **five separate sheets that each carry all 19
villa IDs**. Stage 2 selected one by "most distinct villa IDs", which is satisfied by
all five, so the choice was effectively arbitrary. It picked the wrong one.

### The sheets are different design revisions

Least-squares rigid (Kabsch) fitting between sheets gives RMS 4.0–4.5 m, max 14.6–16.2 m.
The residual is **systematic, not noise**:

| | Deviation |
|---|---|
| Rows B, C | 0.4 – 2.0 m (label-placement jitter) |
| Rows A, E | 4.5 – 16.2 m (**E3 alone moves 16.2 m**) |

Rows B and C are fixed; the end rows moved. That is a design change, not drafting error.

### Which revision is current

Only one sheet carries a title block: **"REVISED SITE PLAN, DT.- 04-11-23"** (variant B).
Chronology across files settles it:

| File | Date | Matches |
|---|---|---|
| SITE PLAN WITH GARDEN LEVELS | 2022-08-17 | variant A, residual **0.00 m** |
| ALL PLANS *(newest drawing in the set)* | 2024-04-16 | variant B, residual **0.00 m** |

Variant A is the 2022 layout. **Variant B is current** — the Nov-2023 revision, carried
forward unchanged into the April 2024 drawing.

Stage 2 has been rebuilt on variant B. Villa span is now **40.7 × 101.3 m**
(variant A was 121.3 × 40.6 m).

### Why terrace elevations did not change

Row base elevations are identical before and after (A 49.00, B 45.50, C 39.72, D 32.92,
E 28.23). The A and E rows moved **along** their terraces rather than up or down them —
which is what a hillside scheme does when units are adjusted. The revision changes plan
position, not terracing.

**Lesson applied:** sheet selection is now explicit — the variant-B sheet is identified by
proximity to its title block, not by a tie-breakable heuristic.

---

## 2. Terrain — densified

| | Before (Stage 2) | Now |
|---|---:|---:|
| Vertices | 103 | **3,136** |
| Faces | 172 | **6,048** |
| Grid | irregular Delaunay | regular 4.0 m |

Resampled from the same Delaunay triangulation over 71 CAD spot levels, so the surface is
unchanged — only its tessellation is finer. Confirmed: villa base elevations shift by
**0.000 m** between the coarse and dense meshes.

Range 23.00 – 53.00 m, 30.00 m fall.

---

## 3. Roads

| | |
|---|---|
| Curves meshed | 8 |
| Centreline length | **652 m** |
| Width | **6.0 m** |

Width is not assumed — the CAD annotates `6.00 M. WIDE INTERNAL ROAD` 31 times.
Roads are draped on the terrain at +0.02 m.

---

## 4. Retaining walls

| | |
|---|---|
| Curves meshed | 27 of 28 |
| Total run | **882 m** |
| Height | 1.8 m — **nominal, not from CAD** |

882 m of retaining structure across a 4.4 ha site confirms how heavily engineered the
terracing is. One curve was too short to mesh.

**Height is the weak number here.** The CAD carries retaining-wall *lines*, not heights.
1.8 m is a placeholder. Real heights are derivable from the difference between adjacent
terrace levels, which the level data supports — that is a Stage 3b refinement.

---

## 5. Vegetation — placed, with a correction

### Correction to earlier vegetation counts

Earlier reports (including Stage 0) cited "612 coconut tree placements" and "2,435
vegetation objects". **Those figures were wrong.** They counted `Curve` objects on tree
layers — which are the line-work that *draws* a handful of tree symbols, not placements.
Proof: all 1,012 such curves in this file occupy a **5.15 × 14.0 m** area, mean object
size **0.12 m**, spanning just **5 distinct 5 m cells**. They are about five glyphs stacked
near the drawing origin.

Real placements are `InstanceReference` block inserts. There are **194** of them.

| Object type | Layer | Count | Spread | Interpretation |
|---|---|---:|---|---|
| Curve | `trees` | 1,010 | 4 × 4 m | symbol line-work |
| InstanceReference | `coconut Trees` | 194 per sheet | 68 × 50 m | **actual placements** |

### The landscape belongs to the superseded layout

The 194 placements appear on the **variant-A (2022)** sheets, replicated three times.
The current REVISED SITE PLAN carries **2**. The scheme was never re-landscaped after the
Nov-2023 layout revision.

### Registration

Variant A was registered onto variant B by least-squares rigid fit over the 19 villa
correspondences: **rotation −0.81°, RMS 4.50 m, max 16.20 m**.

Because that residual is not uniform, every tree is tagged with a confidence taken from
the **measured** residual of its nearest villa — not from an assumed rule:

| Confidence | Nearest-villa residual | Trees |
|---|---|---:|
| high | < 2.5 m | **68** |
| medium | 2.5 – 5 m | **120** |
| low | > 5 m | **6** |

Per-unit residuals are recorded in `vegetation.json`. The worst are E3 (16.20 m),
E2 (9.58), E1 (8.45), A1 (6.66) — planting near those units should be treated as
indicative only.

An earlier draft of this rule assumed "rows B/C/D agree within 2 m". The registration
disproved it — D1–D5 moved 3.3–3.7 m and C3 moved 3.4 m — so the rule was replaced with
the measured values.

### Proxy geometry

Palms are modelled as trunk **9.0 m** with crown spread **7.0 m** — species-typical for
*Cocos nucifera*. These are **not CAD-derived**: the CAD symbol measures 0.82 m, which is
the drawn glyph size, not a canopy dimension. Replace with real assets when available.

### Scale note

194 designed coconut palms across 4.4 ha is sparse against the dense canopy in the aerial
render. The render's surrounding forest is existing context vegetation, which the CAD does
not document. Only the designed planting is modelled here.

---

## 6. Files

```
_stage0/stage3/
  casa-altinho-site.glb    terrain + roads + retaining + 19 villas (237 KB)
  site.json                per-element provenance and counts
  site_view.svg / .png     axonometric verification render
  STAGE3_REPORT.md         this document
```

Stage 2 outputs in `_stage0/stage2/` have been regenerated on variant B.

---

## 7. Next

1. **Register the landscape sheet** and place the 1,012 trees, instanced
2. **Derive real retaining-wall heights** from adjacent terrace level differences
3. **Trace true building footprints** from the per-type floor-plan sheets, replacing the
   fitted rectangles
4. Apply the Stage 0 design reference — 39 PBR materials, 7 lighting setups
5. Draco + KTX2 compression, then the React Three Fiber runtime

### Open dependency

SBUA for the 8 B2–B4 / D1–D5 units is still absent from the CAD and must come from the
developer. It also drives their footprint, currently derived from plot area × an inferred
0.62 coverage factor.
