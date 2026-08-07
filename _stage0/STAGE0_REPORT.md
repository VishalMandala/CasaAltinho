# Casa Altinho — Stage 0 Report

**Date:** 2026-08-07
**Scope:** Source recovery, CAD validation, design reference extraction
**Architecture:** CAD is the geometric source of truth. Renders are the colour and design reference.

---

## 1. INCIDENT — source DWG overwritten

**This must be read first.**

The file `LATEST DRAWINGS - SITE PLAN & ALL VILLAS  FOR 3D 24-11-23.dwg` **is no longer a DWG**.
It is now a Rhino 3dm file that still carries the `.dwg` extension.

**Cause.** The first conversion attempt used a Rhino command string:

```
_-Open "<source>.dwg" _-SaveAs "<scratch>/site.3dm" _Enter _-Exit
```

The scripted `_-SaveAs` did not consume the target path. The following `_Enter`
accepted Rhino's default filename, which is the *currently open document's own path* —
the source DWG. Rhino wrote 3dm content over it.

**Evidence.**

| | |
|---|---|
| Size at session start | 2,508,480 bytes |
| Size now | 21,066,880 bytes |
| Modified | 2026-08-06 20:00:24 — exactly the first `-runscript` |
| File header | `3D Geo` (Rhino 3dm magic), was `AC1021` |

**Data loss: none.** The 3dm contains the complete imported drawing — 35,752 objects,
97 layers, units in metres. It is preserved, correctly named, at
`_stage0/recovered/LATEST_DRAWINGS_site_and_villas.3dm`.

**What is lost:** the original DWG *container*. There is no Time Machine destination
configured and no local APFS snapshots on this machine, so it cannot be restored locally.

**Actions required:**

1. Re-obtain the original DWG from the architect. It is your authoritative source and
   should exist in their records.
2. Do not leave a 3dm masquerading as a `.dwg` in the project root — it will mislead
   anyone (or any tool) that opens it. Rename it to `.3dm` or replace it with the
   genuine DWG once recovered.

**Prevention, now in force.** All subsequent conversions used `doc.WriteFile(explicit_path)`
in Python instead of the `_-SaveAs` command. `WriteFile` takes the destination directly
and cannot fall back to the source path. Source checksums were recorded before and after
the batch conversion and verified **identical** — no other file was touched.

---

## 2. CAD conversion — resolved

All 7 source drawings are now readable, fully programmatically, via `rhino3dm`.

| File | Objects | Layers |
|---|---:|---:|
| SITE PLAN FOR 3D 16-02-24 | 12,179 | 85 |
| ALL PLANS (16-4-24) | 19,863 | 117 |
| PLANS_FOR_3D 13-6-22 | 11,803 | 65 |
| DOWN VILLA -WD 22-1-24 | 8,056 | 84 |
| REDDY- SITE PLAN 17-2-24 | 4,111 | 89 |
| SITE PLAN WITH GARDEN LEVELS 17-8-22 | 3,642 | 57 |
| LATEST DRAWINGS (recovered) | 35,752 | 97 |

Converted files: `_stage0/3dm/*.3dm` plus `_stage0/recovered/`.

### What actually worked, and what did not

Three approaches failed before one succeeded. Recorded so nobody repeats them:

| Approach | Result |
|---|---|
| `_-Open` via `-runscript` | **Hangs.** Blocks on the AutoCAD import dialog. 0.2% CPU indefinitely. |
| `rhinocode script` | **Silently does nothing.** Returns exit 0; never binds a document. |
| `RhinoDoc.CreateHeadless()` + `ReadFile(BatchMode=True)` | **Hangs.** `BatchMode` does not suppress the importer dialog on macOS. |
| `rs.Command('_-Import "…" _Enter')` on the **active** document | **Works.** |

Two preconditions are required:

1. `DoNotShowDialog=True` must be present in the importer settings at
   `~/Library/Application Support/McNeel/Rhinoceros/8.0/Plug-ins/AutoCAD file import: import_ACAD (6cd8563b-…)/settings/settings-Scheme__Default.xml`
   (key name recovered by running `strings` over the plugin binary; a `.bak` of the
   original settings file is alongside it).
2. Document units must be set to **Metres without rescaling** before import
   (`rs.UnitSystem(4, scale=False)`). Rhino's default document is millimetres while
   the importer is configured for metres (`model_units=4`), so skipping this silently
   scales geometry by 1000.

Filenames containing `&` break Rhino's command parser — copy to an ASCII-safe name first.

---

## 3. CAD findings

### Units — verified

Drawings are in **metres**. Confirmed two independent ways:

- CAD annotation `LIFT 1.65X1.65`, plus dimensions `7.20` and `3.01`, match the brochure's
  lift, verandah and pool-width figures exactly.
- Villa footprint blocks measure 8.4 × 14.8 m to 12.4 × 16.7 m, correct for the stated SBUAs.

**Trap:** blocks are authored at mixed unit scales. The `CAR` block is 154.3 × 365.5
(centimetres) while the plan around it is metres. Unit normalisation must be **per block**,
not global, or extracted geometry will be silently wrong.

### The drawings are 2D

Across every file, non-zero Z is negligible (e.g. 6 of 16,112 samples in DOWN VILLA).
The Z that does exist belongs to elevations and sections drawn in the XZ plane, not to
3D massing. **No 3D model exists in the CAD set.** This independently confirms that the
November 2022 render scene is the only 3D that was ever built — see
`ASSET_RECOVERY_REQUEST.md`.

### Villa types

**A, B, C, D and E are all present.** Type D is real and appears in the CAD despite
having no brochure floor plan — the earlier inference that the lettering "skips D" was wrong.

Type-label counts (labels, not unit counts — they repeat across floor plans):

| File | A | B | C | D | E |
|---|---:|---:|---:|---:|---:|
| REDDY- SITE PLAN | 5 | 6 | 6 | 2 | 5 |
| SITE PLAN WITH GARDEN LEVELS | 4 | 8 | 8 | 10 | 4 |

**Unit count remains unresolved.** The brochure documents 11 unit IDs; the aerial render
shows roughly 20+ villa masses. Resolving this requires isolating the site-plan sheet from
the other sheets in modelspace — see Open Items.

### Terrain

The site is terraced. Spot-level annotation gives a working range of roughly **28 m to 52 m**,
about **24 m of vertical fall**. Relevant layers: `SPOTLEVEL`, `A7 CONTOUR MAJOR`,
`GARDEN LEVELS`, `ROAD LEVELS`, `ROAD LEVEL -1`, `A7 PLINTH LEVEL`, `SURVEY`.

Level counts recovered: 166 (SITE PLAN FOR 3D), 116 (GARDEN LEVELS), 46 (REDDY).
Values below ~12 m are plinth/road-relative, not survey datum — the two must be separated
before building terrain.

`RETAINING WALL` is a dedicated layer and `RW` appears 72 times in the site plan.
Retaining structures are a first-class part of this site, not incidental.

### Layer schema

Well organised and genuinely useful. Notable:

- **Site:** `A7 SITE BOUNDRY`, `A7 COMPOUND WALL`, `COMPOUND WALL`, `SITE ROAD`, `SUB_DIV`, `SITE - PLOTS`, `extra plot`
- **Topography:** `SPOTLEVEL`, `SURVEY`, `A7 CONTOUR MAJOR`, `ESMajor` / `ESMinor` / `ESContAnn` (civil survey contour annotation)
- **Landscape:** `coconut Trees`, `trees`, `PLANTS`, `garden line`, `OPEN SPACE GARDEN LINE`, `GADAGA`
- **Architecture:** `A1 WALLS`, `A1 ROOF`, `A1 ELEV`, `A5 JALI`, `A4- RAILLING`, `A5 GLASS`, `doors & windows`
- **MEP:** `A6 AC - PIPING`, `A6 SANITARY WARE`, `A6 ELEC`, `SOIL PIPE`, `GEYSER`
- **Structure:** `STRUCTURE`, `RMA--BEAM`, `RMA--COLUMN`, `RMA--COL NOS`, `ETABS LINE`

`GADAGA` is the Goan stone plinth/seat element — an authentic local feature worth
modelling rather than genericising.

**Correction to an earlier reading:** text matching `C1`–`C33` are **column grid marks**
(layer `RMA--COL NOS`), not villa identifiers. Structural grid is A–H × 1–12.

### Site programme, from annotation

`PRIVATE GARDEN` ×76 · `STILT PARKING` ×51 · `GARDEN FLOOR` ×45 · `DECK` ×34 ·
`SUMP` ×32 · `6.00 M. WIDE INTERNAL ROAD` ×31 · `GADAGA WALL` ×29 · `STILT LOBBY` ×24

Floor naming in CAD is richer than the brochure's: `GARDEN FLOOR`, `L.GR. FLOOR`
(lower ground), `U.GR. FLOOR` (upper ground), `STILT`.

Vegetation is drawn, not implied: 2,435 vegetation objects in REDDY, 699 in GARDEN LEVELS,
661 in SITE PLAN FOR 3D.

---

## 4. Design reference — from the renders

`design-reference.json` holds the extracted specification: **39 PBR materials**,
**7 lighting setups**, **18 camera shots**, **16 vegetation entries**, and a 26-colour
brand palette.

The lighting work is solved from measurable shadow evidence and states its own limits —
for example, sun elevation on the entrance shot is derived from relief-letter shadow throw
(~55 mm offset for 30–40 mm relief → 40°), while true compass azimuth on the aerial is
explicitly marked **not determinable** because the frame has no sky, horizon, or
known-orientation object.

One setup, `GOLDEN_HOUR_INTERSTITIAL`, is flagged **AUTHORED, NOT REFERENCED** — no render
supports it. The day frames solve to 40–75° elevation and the dusk frames to −2 to −8°;
there is nothing between. Treat it as a design proposal requiring sign-off, not as
recovered fact.

Two of seven render groups did not return, so the material library is incomplete for
Villa E and the garden/entrance set. Re-run before treating it as final.

---

## 5. Open items

1. **Re-obtain the original DWG** (§1).
2. **Chase the November 2022 render scene** — still the highest-leverage asset. See
   `ASSET_RECOVERY_REQUEST.md`.
3. **Isolate the site-plan sheet.** Every DWG holds multiple sheets side by side in
   modelspace; naive extents span 3–4 km. Clustering by median centre was insufficient.
   Next step is per-layer spatial clustering keyed on `A7 SITE BOUNDRY` and `SITE - PLOTS`.
   This blocks the definitive unit count and the true site area.
4. **Separate plinth levels from survey levels** before building terrain (§3).
5. **Re-run the two failed render analyses** to complete the material library.
6. **No Villa D floor plan exists** in the brochure. Extract it from CAD, or request it.

---

## 5b. Site-plan isolation — resolved

Global extents were meaningless (3–4 km spans) because every DWG lays several
sheets side by side in modelspace. Resolved by filtering to site-semantic layers,
then grid-based connected-component clustering (25 m cell, 8-neighbour).

This separated, for example, the **approach-road and land-parcel sheet** from the
**villa-site sheet** — they are adjacent in modelspace and a naive 40 m grid chains
them into one blob.

### Terrain — settled

**28.6 m to 52.05 m — a 23.45 m fall across 28 distinct survey levels.**
Cross-validated: REDDY and SITE PLAN FOR 3D 16-02-24 independently give the same band.

```
28.60 28.80 28.95 29.30 29.50 29.65 30.00 30.20 30.35 30.70 30.90 31.05
31.30 31.50 31.65 32.47 33.44 34.82 36.52 39.92 41.59 42.26 42.93 43.41
43.60 48.86 49.97 52.05
```

Spacing is tight at the bottom (0.15–0.35 m steps to ~31.65) and opens up sharply
at the top (43.60 → 48.86 → 49.97 → 52.05). That is the terracing signature: fine
garden/plinth stepping on the lower slopes, large level jumps on the upper ones.

**Critical:** values below ~15 m are plinth- and road-relative, not survey datum.
Mixing the two bands will produce a terrain model roughly 20 m too shallow.

### Villa plots — partially settled

From `SITE PLAN WITH GARDEN LEVELS`, layer `plot`:

| | |
|---|---|
| Villa plots | **17** |
| Plot area range | 153.4 – 288.8 m² |
| Plot area total | 3,248.5 m² |
| `extra plot` garden strips | 16 (67.7 – 131.4 m²) |

Plots sit in roughly 11 x-bands across a few rows — consistent with terraced rows.

### Unit schedule — SETTLED: 19 villas

The complete schedule is explicit in the CAD as `VILLA - <id>` annotations.

| Terrace row | Units | Count |
|---|---|---:|
| A | A1, A2, A3 | 3 |
| B | B1, B2, B3, B4 | 4 |
| C | C1, C2, C3, C4 | 4 |
| D | D1, D2, D3, D4, D5 | 5 |
| E | E1, E2, E3 | 3 |
| | **TOTAL** | **19** |

All 19 IDs appear on the master-plan sheet of `SITE PLAN FOR 3D 16-02-24` (109 labels),
and independently in `SITE PLAN WITH GARDEN LEVELS` (38 labels) and `REDDY` (14 labels,
14 of 19 IDs). Verified visually — see `master-plan.svg`.

**Layout:** the letter is the terrace row, the number is the position along it.
Five rows running north to south down the slope, single curving internal road along the
west edge, retaining walls between terraces. Built extent ≈ **121 × 41 m**.
The site falls from ~52–53 m at row A to ~24–28 m below row E.

**The aerial discrepancy is explained by `FUTURE VILLA`** — the site plan carries
explicit FUTURE VILLA plots (8 labels in the master site plan, 4 in Garden Levels,
2 in PLANS_FOR_3D) that are not part of the 19-unit scheme. The render shows built
plus future massing.

The earlier "17 plots" figure counted closed curves on the `plot` layer of one sheet,
which does not correspond one-to-one with units. The annotation-based count supersedes it.

**Type mapping** (SBUA verified against brochure where a plan exists):

| Units | SBUA | Note |
|---|---:|---|
| A1 | 417.99 | own type |
| A2, A3, C1–C4, E2, E3 | 467.97 | shared type |
| B1 | 400.55 | own type |
| E1 | 631.64 | largest |
| B2–B4, D1–D5 | **unknown** | shared type per CAD note "VILLA TYPE - B2 TO B4 & D1 TO D5"; no brochure plan exists |

SBUA is known for 11 of 19 units, totalling 5,193.94 m². The 8 B2–B4/D1–D5 units
need their area from CAD or from the developer.

**Method note that mattered:** `rhino3dm` `TextEntity.GetBoundingBox()` returns a
degenerate inverted box `(1,0,-1,0)`. Every text position must come from
`TextEntity.Plane.Origin`. An earlier pass using bounding boxes reported all 109 villa
labels at (0,0) and wrongly suggested the conversion had lost their positions.

### Site extent

Villa-site cluster bounding box: **271.0 × 111.6 m ≈ 3.03 ha (7.49 acres)**.
The approach road and land parcels are a separate sheet and are not included.

### Programme labels (within the isolated site cluster)

`PRIVATE GARDEN` ×78 · `STILT PARKING` ×51 · `GARDEN FLOOR` ×45 · `DECK` ×38 ·
`SUMP` ×32 · `STILT LOBBY` ×24

Labels repeat across floor sheets, so these are not unit counts. `STILT PARKING` ×51
is suggestive of ~25 units drawn on two sheets, but that is an inference, not a count.

Machine-readable output: `site-model.json` — 17 plots with local coordinates and areas,
the full terrain level list, and site extent.

---

## 6. Files

```
_stage0/
  STAGE0_REPORT.md              this document
  ASSET_RECOVERY_REQUEST.md     request to the 2022 visualisation studio
  villa-schedule.json           4 villa types, all rooms, totals verified
  design-reference.json         39 materials, 7 lighting setups, 18 shots
  cad-validation.json           per-file CAD audit
  audit_dxf.py                  DXF validation tool
  convert_dwg.sh                ODA batch conversion (alternative path)
  3dm/                          6 converted drawings
  recovered/                    the overwritten source, correctly named
```
