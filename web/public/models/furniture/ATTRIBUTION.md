# Furniture library — provenance and licence

Every GLB in this directory, where it came from, and under what terms.
This file ships WITH the assets: the raw download tree under `_vendor/` is
gitignored, so this is the attribution record that survives into the repo.

## Third-party — Poly Haven, CC0 1.0 Universal

CC0 is a public-domain dedication: commercial use is permitted and attribution is
**not** legally required. The authors are credited below regardless, as good practice.

Source: https://polyhaven.com/models — re-downloadable via https://api.polyhaven.com

| asset | author(s) | shipped size |
|---|---|---|
| `ceramic_vase_01.glb` | James Ray Cock | 309 KB |
| `ceramic_vase_02.glb` | James Ray Cock | 402 KB |
| `coffee_table_round_01.glb` | Ulan Cabanilla | 224 KB |
| `dining_chair_02.glb` | James Ray Cock | 650 KB |
| `drawer_cabinet.glb` | Ulan Cabanilla | 874 KB |
| `mid_century_lounge_chair.glb` | Kuutti Siitonen | 309 KB |
| `modern_arm_chair_01.glb` | Vibrant Nordic | 430 KB |
| `modern_ceiling_lamp_01.glb` | James Ray Cock | 228 KB |
| `modern_coffee_table_01.glb` | Amin | 228 KB |
| `modern_coffee_table_02.glb` | Amin | 968 KB |
| `modern_wooden_cabinet.glb` | Patrik Pangerl | 1248 KB |
| `side_table_01.glb` | James Ray Cock | 221 KB |
| `steel_frame_shelves_03.glb` | Ulan Cabanilla | 480 KB |
| `wooden_display_shelves_01.glb` | James Ray Cock | 203 KB |

Modifications from the originals: textures resampled to 512 px and re-encoded as
JPEG, all buffers and images inlined into a single self-contained `.glb`. Material
graphs (base colour / metallic-roughness / normal / occlusion) are passed through
unaltered. CC0 permits modification without condition.

## Authored for this project

Built procedurally — no third-party source, no licence obligations. Poly Haven has
no sofa, no contemporary bed and no sanitaryware, and those are the largest
categories in the CAD schedule.

| asset | CAD category | size |
|---|---|---|
| `basin.glb` | basin | 32 KB |
| `bed_double.glb` | bed_double | 80 KB |
| `bed_single.glb` | bed_single | 72 KB |
| `dining_table.glb` | table | 13 KB |
| `sofa_2seat.glb` | sofa | 82 KB |
| `sofa_3seat.glb` | sofa | 97 KB |
| `wc.glb` | wc | 34 KB |

Method: procedural: rounded boxes (convex hull of corner spheres), tapered legs, standard furniture dimensions.
Palette: stage14 render extraction.

## Not covered here

`web/public/textures/` and `web/public/plans/` are NOT in this library. Those are
derived from the client's own commissioned 2022 renders and brochure, which is a
different rights position from CC0 — see `_stage0/ASSET_RECOVERY_REQUEST.md`.
