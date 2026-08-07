# Footprint Tracing — Investigated and Rejected

**Date:** 2026-08-07
**Conclusion:** True villa footprints cannot be reliably auto-traced from this drawing set.
Fitted rectangles are retained.

---

## What was tried

### Attempt 1 — largest closed wall curve per sheet
Returned 697.19 m² on every floor of every type: the **outer sheet border**.
Identified and excluded, along with 657.69 m² (inner border) and 377.64 m²
(drawing viewport frame).

### Attempt 2 — PCA-oriented bounding box over villa-scale wall points
Traced-area ÷ brochure-floor-area across 9 floors with known areas:

| | ratio |
|---|---:|
| min | 0.686 |
| max | 2.181 |
| mean | 1.428 |

A bounding box that merely overshoots a floor area would give a **roughly constant**
ratio. A 3.2× spread means the trace captures different things on different sheets —
sometimes the building, sometimes partial geometry, sometimes adjacent sheet bleed.
Not usable.

### Attempt 3 — is there a clean outline polyline at all?
Searched every closed curve in the plausible floor-plate range (50–260 m², span < 21 m):

| Type | Sheet | Closed outline found |
|---|---|---|
| C1–C4 | Lower Ground / Stilt / First / Second | **NONE** |
| E1 | Lower Ground / Stilt / First / Second | **NONE** |
| B2-B4/D1-D5 | Second / First / Upper Ground | **NONE** |

Only 55 such curves exist in the whole file, mostly on `SITE - REFERENCE LINES` (20) and
`SITE - PLOTS` (14) — plot rectangles, not buildings.

---

## Why — this is normal CAD, not a defect

Architectural floor plans are drawn as **wall pairs**: two parallel lines per wall, broken
at every door and window opening. Nothing in the drawing represents "the building
outline" as a single closed entity, because nothing needs to — the outline is implied by
the wall linework, and a human reads it.

Recovering it programmatically means reconstructing topology: offsetting wall centrelines,
joining at corners, closing gaps at openings, then extracting the outer loop. That is a
CAD-reconstruction task, not a data extraction, and it is error-prone on drawings with
this much interior partition, hatch and dimension linework on the same layers.

---

## What is retained

**Fitted rectangles**, from verified SBUA ÷ 4 storeys at the CAD-observed 1.57 aspect
ratio. These are dimensionally grounded — the areas are correct even though the outline
shape is nominal — and demonstrably better than any trace produced above.

---

## Recommended routes to real footprints

**1. Manual trace — cheap and exact.** Five outlines (types A1, B1, C, E1, B/D) drawn once
in Rhino over the existing floor plans, saved as closed polylines. Perhaps 30 minutes for
someone with the file open. Exact result, no reconstruction risk.

**2. Recover the November 2022 render scene** — see `ASSET_RECOVERY_REQUEST.md`. That
model contains real 3D building geometry, which supersedes footprints entirely. Still the
highest-leverage outstanding item in the project.

**3. Automated wall-topology reconstruction** — possible, but the least attractive: highest
effort, highest error risk, and made redundant by either route above.

---

## Impact if left as is

Plan positions, terrace elevations, storey heights and floor areas are all CAD-accurate.
Only the building *outline shape* is nominal. For master-plan navigation, unit selection
and site-scale camera work this is not a limitation. It becomes one at close-range
exterior views, which is exactly where route 1 or 2 should land first.
