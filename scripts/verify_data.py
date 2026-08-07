#!/usr/bin/env python3
"""Verify the CAD-derived deliverables are well-formed and mutually consistent.

Runs independently of the web app so the data can be regenerated and checked
without a Node toolchain. Every assertion below encodes a fact established during
Stages 0-5 and cross-checked against the architect's CAD or the brochure.

Usage:  python3 scripts/verify_data.py
Exit:   0 all good, 1 on any failure (suitable for CI)
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "web", "public", "data")

failures: list[str] = []
checks = 0


def check(label: str, cond: bool, detail: str = "") -> None:
    global checks
    checks += 1
    if not cond:
        failures.append(f"{label}{f' — {detail}' if detail else ''}")


def load(name: str):
    path = os.path.join(DATA, name)
    if not os.path.exists(path):
        failures.append(f"missing file: {name}")
        return None
    with open(path) as f:
        return json.load(f)


schedule = load("unit-schedule.json")
massing = load("massing.json")
terraced = load("terraced.json")
palms = load("palms.json")
design = load("design-reference.json")

if any(x is None for x in (schedule, massing, terraced, palms, design)):
    print("\n".join(failures))
    sys.exit(1)

# ---- unit schedule --------------------------------------------------------
EXPECTED_IDS = [
    "A1", "A2", "A3",
    "B1", "B2", "B3", "B4",
    "C1", "C2", "C3", "C4",
    "D1", "D2", "D3", "D4", "D5",
    "E1", "E2", "E3",
]
ids = sorted(u["unit_id"] for u in schedule["units"])
check("19 units", schedule["total_units"] == 19, f"got {schedule['total_units']}")
check("unit ids", ids == sorted(EXPECTED_IDS), f"got {ids}")
check("terrace split", schedule["by_type"] == {"A": 3, "B": 4, "C": 4, "D": 5, "E": 3},
      f"got {schedule['by_type']}")

# ---- layout revision ------------------------------------------------------
rev = massing.get("layout_revision", "")
check("current layout revision", "REVISED SITE PLAN" in rev and "04-11-23" in rev,
      f"got {rev!r} — must not be the superseded 2022 layout")

# ---- SBUA -----------------------------------------------------------------
BROCHURE = {
    "A1": 417.99, "B1": 400.55, "E1": 631.64,
    "A2": 467.97, "A3": 467.97, "C1": 467.97, "C2": 467.97,
    "C3": 467.97, "C4": 467.97, "E2": 467.97, "E3": 467.97,
}
UNKNOWN = {"B2", "B3", "B4", "D1", "D2", "D3", "D4", "D5"}
sbua = {u["unit_id"]: u["sbua_sqm"] for u in schedule["units"]}
for uid, want in BROCHURE.items():
    got = sbua.get(uid)
    check(f"SBUA {uid}", got is not None and abs(got - want) < 0.005, f"want {want}, got {got}")
for uid in UNKNOWN:
    check(f"SBUA {uid} stays null", sbua.get(uid) is None,
          f"got {sbua.get(uid)} — must not be invented; absent from the CAD")
check("11 of 19 have SBUA", sum(1 for v in sbua.values() if v is not None) == 11)

# ---- terracing ------------------------------------------------------------
PLATFORMS = {"A": 49.00, "B": 45.50, "C": 39.72, "D": 32.92, "E": 28.23}
for row, want in PLATFORMS.items():
    got = terraced["rows"][row]["platform_z_m"]
    check(f"platform {row}", abs(got - want) < 0.005, f"want {want}, got {got}")

zs = [terraced["rows"][r]["platform_z_m"] for r in ["A", "B", "C", "D", "E"]]
check("terraces step downhill", all(zs[i] < zs[i - 1] for i in range(1, len(zs))), f"{zs}")

riser_sum = sum(terraced["risers_m"].values())
fall = zs[0] - zs[-1]
check("risers sum to the A-to-E fall", abs(riser_sum - fall) < 0.02,
      f"risers {riser_sum:.2f} vs fall {fall:.2f}")

walls = terraced["retaining_walls"]
check("retaining walls present", len(walls) >= 20, f"got {len(walls)}")
check("no 1.8 m placeholder survives", all(abs(w["height_m"] - 1.8) > 1e-9 for w in walls),
      "a wall still carries the pre-Stage-4 placeholder height")
risers = [abs(v) for v in terraced["risers_m"].values()]
from_riser = [w for w in walls if any(abs(w["height_m"] - r) < 0.01 for r in risers)]
check("wall heights derive from risers", len(from_riser) >= len(walls) - 1,
      f"{len(from_riser)}/{len(walls)} match a riser")

# ---- massing --------------------------------------------------------------
check("4 storeys", massing["massing"]["storeys"] == 4)
check("3.15 m floor-to-floor", abs(massing["massing"]["floor_to_floor_m"] - 3.15) < 0.005)
check("19 villa masses", len(massing["villas"]) == 19, f"got {len(massing['villas'])}")

zmin, zmax = massing["terrain"]["z_min"], massing["terrain"]["z_max"]
for v in massing["villas"]:
    check(f"{v['unit_id']} within terrain band",
          zmin <= v["terrain_z_m"] <= zmax,
          f"{v['terrain_z_m']} outside [{zmin}, {zmax}]")

row_a = [v["terrain_z_m"] for v in massing["villas"] if v["unit_id"].startswith("A")]
check("row A is a level platform", max(row_a) - min(row_a) < 0.05,
      f"spread {max(row_a) - min(row_a):.3f} m")

sched_ids = {u["unit_id"] for u in schedule["units"]}
mass_ids = {v["unit_id"] for v in massing["villas"]}
check("schedule and massing agree on ids", sched_ids == mass_ids,
      f"only in schedule: {sched_ids - mass_ids}, only in massing: {mass_ids - sched_ids}")

# ---- vegetation -----------------------------------------------------------
check("194 palms", palms["count"] == 194 and len(palms["palms"]) == 194,
      f"count {palms['count']}, list {len(palms['palms'])}")
valid_conf = {"high", "medium", "low"}
check("every palm confidence-tagged",
      all(p.get("confidence") in valid_conf for p in palms["palms"]))

# ---- design reference -----------------------------------------------------
check("material library", len(design["material_library"]) >= 30)
check("lighting setups", len(design["lighting_setups"]) >= 4)
check("camera shot list", len(design["camera_shot_list"]) >= 10)
golden = [l for l in design["lighting_setups"] if "GOLDEN" in l["name"].upper()]
check("golden hour still flagged as authored", bool(golden) and
      any("AUTHORED" in (g["name"] + g.get("notes", "")).upper() or
          "NOT REFERENCED" in (g["name"] + g.get("notes", "")).upper() for g in golden),
      "the un-grounded lighting preset must stay labelled")

# ---- report ---------------------------------------------------------------
print(f"data verification: {checks - len(failures)}/{checks} checks passed")
if failures:
    print("\nFAILURES:")
    for f in failures:
        print(f"  ✗ {f}")
    sys.exit(1)
print("all deliverable data is self-consistent")
sys.exit(0)
