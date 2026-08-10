"""Recover the real plan rotation of every furniture block from the CAD.

  python3 scripts/extract_block_rotation.py

Stage 8 recorded each furniture block's position and bounding-box size but discarded
its transform, so placement was inferring orientation from whether the box was wider
than deep. That is wrong for any square-ish block and wrong for anything at 45 degrees,
and it is why furniture does not line up with the drawing.

The drawing's InstanceReference objects carry a full 4x4 transform. 342 of them exist
and 68% are rotated off zero — 90, -90, 180 and a handful of 45s. This reads the plan
angle straight off the transform's upper-left 2x2 and writes it back into
furniture.json as `rot_deg`, keyed by position so the existing records are preserved.

Blocks are matched to stage-8 records by nearest centre within a tight radius. The CAD
frame is absolute; stage 8's coordinates are per-floor local, so matching is done in
absolute space by re-deriving the same floor origins stage 8 used.
"""
import json, math, os, re, collections

import rhino3dm as r

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_stage0/3dm/ALL_PLANS_16-4-24.3dm")
FURN = os.path.join(ROOT, "_stage0/stage8/furniture.json")

FMT = re.compile(r"\\[A-Za-z][^;]*;")
FLOORP = re.compile(r"(LOWER GROUND|UPPER GROUND|STILT|FIRST|SECOND|GROUND)\s*FLOOR\s*PLAN", re.I)
WALL_LAY = re.compile(r"^(a1 walls|wall|walls|rcc)$", re.I)
FURN_LAY = re.compile(r"^(furn|a5 furn|furniture)$", re.I)
SAN_LAY = re.compile(r"sanitary", re.I)
DOOR_LAY = re.compile(r"^(door|doors & windows|a4 door win|window1|wd dim)$", re.I)
TYPES = {
    "A2/A3": re.compile(r"TYPICAL\s+VILLA.*TYPE.*A2\s*&\s*A3", re.I),
    "B-1": re.compile(r"VILLA\s*TYPE\s*[-–]?\s*B1\b", re.I),
    "C1-C4": re.compile(r"VILLA\s*TYPE\s*[-–]?\s*C1\s*To\s*C4", re.I),
    "E-1": re.compile(r"VILLA\s*[-–]?\s*E1\b", re.I),
    "B/D-shared": re.compile(r"TYPICAL\s+UPWARD\s+VILLAS", re.I),
}
FKEY = {"LOWER GROUND": "lowerGround", "UPPER GROUND": "upperGround", "STILT": "stilt",
        "FIRST": "first", "SECOND": "second", "GROUND": "ground"}


def clean(s):
    s = " ".join(str(s).replace("\\P", " ").split())
    return FMT.sub("", s).replace("{", "").replace("}", "").strip()


def fkey(t):
    u = t.upper()
    for k, v in FKEY.items():
        if k in u:
            return v
    return None


m = r.File3dm.Read(SRC)
layers = {i: (l.Name or "?") for i, l in enumerate(m.Layers)}

texts, walls, blocks = [], [], []
for o in m.Objects:
    try:
        g = o.Geometry
        lay = layers.get(o.Attributes.LayerIndex, "?")
        k = str(g.ObjectType).split(".")[-1]
        if k == "Annotation":
            s = clean(getattr(g, "PlainText", "") or "")
            p = g.Plane.Origin
            if s and math.isfinite(p.X) and abs(p.X) < 1e7:
                texts.append({"t": s, "x": p.X, "y": p.Y})
            continue
        bb = g.GetBoundingBox()
        if not bb:
            continue
        cx, cy = (bb.Min.X + bb.Max.X) / 2, (bb.Min.Y + bb.Max.Y) / 2
        if not math.isfinite(cx) or abs(cx) > 1e7:
            continue
        w, h = bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y
        if WALL_LAY.match(lay.strip()):
            walls.append({"x": cx, "y": cy, "w": w, "h": h})
            continue
        if k != "InstanceReference":
            continue
        if not (FURN_LAY.match(lay.strip()) or SAN_LAY.search(lay)
                or DOOR_LAY.match(lay.strip())):
            continue
        x = g.Xform
        ang = math.degrees(math.atan2(x.M10, x.M00))
        blocks.append({"x": cx, "y": cy, "rot": ang})
    except Exception:
        pass

print(f"  block instances with a transform: {len(blocks)}")

data = json.load(open(FURN))
matched = missed = 0
hist = collections.Counter()

for label, rx in TYPES.items():
    tv = data["types"].get(label)
    if not tv:
        continue
    anchors = [t for t in texts if rx.search(t["t"].strip())]
    if not anchors:
        continue
    cols = {}
    for c in {round(a["x"] / 40) * 40 for a in anchors}:
        cols[c] = sum(1 for t in texts if abs(t["x"] - c) < 30 and FLOORP.search(t["t"]))
    cbase = max(cols, key=lambda k: cols[k]) if cols else 0
    titles = [t for t in texts if FLOORP.search(t["t"]) and abs(t["x"] - cbase) < 30]
    if not titles:
        continue
    cx0 = sum(t["x"] for t in titles) / len(titles)

    for t in titles:
        fk = fkey(t["t"])
        if not fk or fk not in tv.get("floors", {}):
            continue
        lo, hi = t["y"] - 1.5, t["y"] + 30
        # stage 8's origin: wall-layer bbox mins in a +/-17 m band
        fw = [w for w in walls if abs(w["x"] - cx0) < 17 and lo <= w["y"] <= hi
              and w["w"] < 25 and w["h"] < 25]
        if not fw:
            continue
        ox = min(w["x"] - w["w"] / 2 for w in fw)
        oy = min(w["y"] - w["h"] / 2 for w in fw)
        near = [b for b in blocks if abs(b["x"] - cx0) < 17 and lo <= b["y"] <= hi]

        for it in tv["floors"][fk]["items"]:
            ax, ay = it["x_m"] + ox, it["y_m"] + oy      # back to absolute CAD space
            best, bd = None, 0.35
            for b in near:
                d = math.hypot(b["x"] - ax, b["y"] - ay)
                if d < bd:
                    bd, best = d, b
            if best is None:
                missed += 1
                continue
            a = round(best["rot"], 1)
            it["rot_deg"] = a
            hist[round(a / 45) * 45] += 1
            matched += 1

print(f"  matched {matched} items to a block transform, {missed} without one")
print("  recovered plan rotations (snapped to 45 deg for the histogram):")
for a, n in sorted(hist.items()):
    print(f"     {a:6.0f}  {n}")

data["rotation_source"] = (
    "InstanceReference transform from ALL_PLANS_16-4-24.3dm; rot_deg is the plan angle "
    "in degrees CCW. Items without a match keep no rot_deg and fall back to the "
    "footprint-aspect heuristic."
)
json.dump(data, open(FURN, "w"), indent=1)
print(f"  wrote {FURN}")
