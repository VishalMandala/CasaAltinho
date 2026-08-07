# Villa Detail & Floor Selector — Phased Development Plan

**Goal:** selecting a villa reveals its type, a floor selector, per-floor room schedule
with dimensions, the floor-plan graphic, and a matching highlight on the 3D mass.

**Constraint:** no interior 3D geometry exists and none is being created. Everything
below works from data already held, plus one new extraction pass.

---

## What exists today, and how good it is

| Source | Covers | Per-floor areas | Rooms | Rooms grouped by floor? |
|---|---|---|---|---|
| `villa-schedule.json` (brochure) | A-1, B-1, C/E/A-standard, E-1 | **yes, verified** | yes | **no — flat list** |
| `villa-type-BD.json` (CAD) | B2–B4 / D1–D5 | no (SBUA absent) | yes | yes, but **defective** |
| Brochure PDF pp. 8–12 | all 4 brochure types | — | — | graphics, 4 plans per page |

Five types cover all 19 units. Two blocking data defects, both found by inspection:

**Defect 1 — B/D room labels are mispaired.** The extraction matched each dimension to
its nearest room word within 3 m, which fails where labels cluster:

```
LIFT           5.60 × 2.17 = 12.15   (a lift is 1.65 × 1.65)
LIFT           3.68 × 2.96 = 10.89
SWIMMING POOL  7.19 × 1.55           (duplicate, different dims)
```

**Defect 2 — brochure rooms have no floor attribution.** `key_rooms` is a flat dict per
type. A floor selector cannot use it as-is.

Also: floor naming is inconsistent across sources — A-1 uses `lower_ground`, B-1 uses
`ground`, the CAD sheets say `UPPER GROUND FLOOR PLAN`. Needs normalising once.

---

## Phase 1 — Fix the room extraction

**Do:** replace nearest-label matching with a geometric approach. Room labels in these
drawings are two stacked MTEXT entities — name above, dimension below, sharing an x
centre within ~0.5 m and separated by roughly one text height in y. Pair on that
relationship instead of raw proximity, and reject any pair whose implied area is
impossible for its name (a lift over 5 m², a toilet over 12 m²).

**Gate:**
- No room type appears twice on one floor with different dimensions
- Every `LIFT` resolves to 1.65 × 1.65 (±0.05) — this is the canary; it is stated
  explicitly in both the CAD and the brochure
- Sum of room areas per floor falls within 70–95% of the stated floor area for the
  four types where that figure is known

**Risk:** the stacked-label assumption may not hold on every sheet. Mitigate by
reporting per-floor confidence and failing loudly rather than emitting a bad pair.

---

## Phase 2 — Attribute brochure rooms to floors

**Do:** re-extract brochure pages 8–12 with positions. Each page lays four floor plans
side by side, titled beneath (`LOWER GROUND FLOOR PLAN`, `STILT FLOOR PLAN`, …). Cluster
room labels by x into four bands, then assign each band the floor whose title sits below
it. This is the same sheet-isolation technique that resolved the site-plan revisions,
applied at page scale.

**Gate:**
- Every room lands in exactly one floor band
- Band count is 4 per type page
- Known anchors land correctly: swimming pool and living on **Second**, car parking on
  **Stilt**, master bedroom on **First** — the inverted section established in Stage 0

**Risk:** page 12 (E-1) had partially illegible text. If a band is under-populated,
mark that floor `partial` rather than presenting a short list as complete.

---

## Phase 3 — Floor-plan graphics

**Do:** render brochure pages 8–12 at 200 dpi and crop each into its four constituent
plans using the x-bands from Phase 2. Export WebP at two widths (1200 / 2400) for
retina. Roughly 20 images.

**Gate:** each crop contains exactly one plan with its title; no bleed from neighbours;
total payload under ~2 MB.

**Explicitly not doing:** tracing these into vector or making rooms clickable on the
image. They are brochure raster. Interactive room hotspots need traced geometry — that
is the same tracing job as villa footprints, and it should wait for the render scene.

---

## Phase 4 — Canonical type model

**Do:** merge everything into one `villa-types.json`:

```
type            id, label, applies_to[unit ids], sbua_sqm | null
  floors[]      key (lowerGround|stilt|first|second), label,
                area_sqm | null, area_source,
                plan_image, rooms[]
  rooms[]       name, w_m, h_m, area_sqm, confidence
```

Normalise the floor keys across sources here, once, so the UI never branches on
provenance. Every unit maps to exactly one type; every field carries whether it came
from brochure, CAD, or is unknown.

**Gate:** all 19 units resolve to a type; all 5 types present; a schema test asserts no
unit is orphaned and no area is silently zero rather than null.

---

## Phase 5 — UI

**Do:** extend the existing selection panel. On selecting a villa:

- Type badge and which other units share it ("shared with C1–C4, E2, E3")
- Floor tabs: Lower Ground · Stilt · First · Second, each showing its area
- Room table for the active floor: name, dimensions, area
- Floor-plan image with pinch/zoom on mobile
- Total SBUA, or the existing "not in CAD" note for B/D

Mobile keeps the bottom-sheet pattern already built; the floor tabs become a horizontal
scroller.

**Gate:** keyboard navigable, floor tabs are real tab semantics (`role="tablist"`),
works at 375 px, no layout shift when switching floors.

---

## Phase 6 — 3D tie-in

**Do:** this is the part that makes it more than a brochure viewer. Each villa mass is
4 storeys at 3.15 m. Selecting a floor highlights that 3.15 m band on the 3D mass at its
true elevation (`terrain_z + floorIndex × 3.15`), and the camera eases to that band's
height. The 2D schedule and the 3D model stay in register without any interior geometry.

**Gate:** highlighted band elevation matches `massing.json` for the unit; camera keeps
parallel verticals (no roll), consistent with the reference renders.

**Risk:** the villa mass is a single box, so the band is a shader/overlay effect rather
than real geometry. Fine at master-plan distance; it will look approximate up close.

---

## Phase 7 — Tests and QA

Extend the existing 35-test suite and the 64 data assertions:

- Every unit resolves to exactly one type
- Every type has 4 floors
- Every `LIFT` is 1.65 × 1.65 — the extraction canary
- Room-area sums stay within the 70–95% band where floor areas are known
- Brochure-derived floor areas still match the originals to 2 dp
- Every floor either has a plan image or is explicitly marked as lacking one

---

## Sequence and dependencies

```
Phase 1 (fix B/D rooms) ─┐
Phase 2 (floor attrib.)  ├─→ Phase 4 (model) ─→ Phase 5 (UI) ─→ Phase 6 (3D) ─→ Phase 7
Phase 3 (plan images) ───┘
```

Phases 1–3 are independent and can run in parallel. Phase 4 is the barrier. Phases 5–7
are sequential.

---

## What this deliberately does not solve

- **Interiors.** No interior geometry exists. Walkthroughs need the render scene.
- **Furnished/unfurnished toggle.** Requires furniture geometry.
- **Clickable rooms on the plan image.** Requires traced vector plans.
- **B/D floor areas.** SBUA is absent from the CAD; that type will show rooms without
  areas until the developer supplies the figure.

---

## Honest assessment

Phases 1–5 produce a genuinely useful sales tool from data already held. Phase 6 is what
distinguishes it from a PDF viewer.

The main risk is Phase 1: the room extraction is currently wrong in a visible way, and
if the stacked-label assumption does not hold across all sheets, some floors will ship
partial. That is recoverable — mark them partial — but it should be known before, not
after.
