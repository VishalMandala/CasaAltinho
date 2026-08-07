# Casa Altinho — Stage 4: Terraced Terrain & Retaining Walls

**Date:** 2026-08-07
**Output:** `casa-altinho-terraced.glb` (608 KB) — terraced terrain, roads,
26 retaining walls at derived heights, 19 villas, 194 palms.

---

## The finding that drove this stage

I set out to derive retaining-wall heights by sampling terrain either side of each wall.
It returned **0.60 – 1.19 m, mean 0.76 m** — implausible on a site with 3.5–6.8 m steps
between rows. Rather than ship it, I profiled the terrain between two rows:

```
C1 -> D1, 31.1 m apart, 7.47 m drop
  0%  39.12    30%  37.32    60%  35.31    90%  32.60
 10%  38.50    40%  36.62    70%  34.48   100%  31.65
 20%  37.96    50%  35.97    80%  33.55
```

**A linear 24% ramp with no step anywhere.** The terrain model was not terraced at all.

Cause: 71 spot levels over 191 × 251 m is **one point per 675 m², ~26 m mean spacing**.
Delaunay interpolation across that cannot produce flat platforms with sharp edges — it
can only ramp. My wall-height method was therefore measuring ramp gradient, not wall
height. (Sanity check: 2.5 m sampling offset × 2 × 24% ≈ 1.2 m, which is exactly the
range it returned.)

---

## Terraces are real — the evidence

| Evidence | Source |
|---|---|
| Row A varies **0.02 m** across its 3 units | measured, Stage 2 |
| Dedicated `GARDEN LEVELS`, `A7 PLINTH LEVEL`, `ROAD LEVELS` layers | CAD layer schema |
| 838 m of drawn retaining wall | CAD geometry |
| Stepped platforms clearly visible | aerial render |

So platforms are set flat at each row's measured elevation, and the interpolated surface
is kept only outside the villa zone.

---

## Result

| Row | Units | Platform z | Riser to next |
|---|---:|---:|---:|
| A | 3 | 49.00 m | 3.50 m |
| B | 4 | 45.50 m | 5.78 m |
| C | 4 | 39.72 m | 6.80 m |
| D | 5 | 32.92 m | 4.69 m |
| E | 3 | 28.23 m | — |

The C1 → D1 profile now steps **39.72 → 32.92 in a single 6.80 m riser**, against a
maximum 0.75 m change on the old smooth surface.

### Retaining-wall heights — now derived, not placeholder

The risers **are** the wall heights. That is the honest route to them, since direct
measurement was invalidated by terrain smoothness.

| Riser | Height | Walls |
|---|---:|---:|
| A → B | 3.50 m | 7 |
| B → C | 5.78 m | 9 |
| C → D | 6.80 m | 6 |
| D → E | 4.69 m | 3 |
| outside terrace bands | 1.20 m (nominal) | 1 |

26 walls, **838 m total run**, heights **1.20 – 6.80 m**. Previous value was a flat
1.8 m placeholder for every wall.

Terrain is now a 3.0 m grid: 5,525 vertices, 10,752 faces.

---

## Rejected: traced villa footprints

I attempted true per-villa footprints from wall geometry on the current-revision sheet.
**Rejected.** Results ranged **2.5 to 215.6 m²** against an expected ~100–160 m²:

| Unit | Traced | Verdict |
|---|---|---|
| D1–D5 | 0.24 × 20.38 m (4.9 m²) | a line, not a footprint |
| A3 | 13.11 × 16.45 m (215.6 m²) | caught neighbouring geometry |
| C2, C3 | 8.24 × 12.08 m (99.6 m²) | plausible |

Villas sit ~10 m apart, so any trace radius large enough to capture one building also
catches its neighbours, roads and boundary walls. The site sheet does not carry clean
per-villa outlines — those exist only on the per-type floor-plan sheets, drawn as
standalone plans that would need tracing and then placing at each villa's position and
rotation. That is a separate job, not a refinement.

**Fitted rectangles are retained.** They are dimensionally defensible (verified SBUA ÷ 4
storeys at the CAD-observed 1.57 aspect) and are not worse than a bad trace.

---

## Caveats

1. **Platform half-depth of 16 m is a modelling choice**, not a CAD dimension. It sets how
   far each flat platform extends from its row centre before the riser begins. Plot depths
   from the type sheets would replace it.
2. **Wall heights are inter-row deltas**, so every wall on a given riser gets the same
   height. Real walls vary along their length. Correct to first order; not surveyed.
3. **Footprints remain fitted rectangles** (see above).
4. Vegetation confidence tags from Stage 3b still apply — 68 high, 120 medium, 6 low.

---

## Files

```
_stage0/stage4/
  casa-altinho-terraced.glb   full site model, 608 KB
  terraced.json               row platforms, risers, per-wall heights, caveats
  terrace_view.svg / .png     verification render
  STAGE4_REPORT.md            this document
```

---

## Next

1. **Trace type-sheet footprints** and place them per unit — the last significant
   geometry gap
2. Apply the Stage 0 design reference (39 PBR materials, 7 lighting setups)
3. Draco + KTX2 compression
4. React Three Fiber runtime: camera system, master-plan UI, villa selector

### Open dependency

SBUA for the 8 B2–B4 / D1–D5 units, still absent from the CAD. It drives both their
massing footprint and the unit schedule.
