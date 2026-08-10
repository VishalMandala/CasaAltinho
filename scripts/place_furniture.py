"""Place the real furniture library into all 19 villas, in world coordinates.

Stage 13 baked category-sized BOXES into villas-interior.glb and skipped every
'unidentified_block' outright, so 45 furniture-layer groups — the living and bedroom
sets, the largest pieces in the drawing — were never placed at all. This emits a
placement manifest the web app instances real GLB models from instead.

FRAME. Reproduces stage 13's transform chain exactly, because being wrong here puts a
sofa through a wall:

    local (furniture)  = (x_m, 0, -y_m)                       # CAD floor frame
    local (centred)   += (-ex/2, floor_index * FH, +ey/2)     # centre plan, lift floor
    world             += (v.x_m, v.terrain_z_m, -v.y_m)       # site position

ex/ey are recomputed here from the CAD with stage 13's own selection predicate rather
than read from a stage JSON: stage 10 and stage 11 disagree on 6 of 18 floor extents
(stage 10 counts stair layers, stage 11 does not) and picking the wrong one shifts
every item on that floor by up to 2.5 m.
"""
import json, math, os, re, collections
import rhino3dm as r

ROOT = "/Users/vijeethrao/Projects/Vishal/Projects/Casa Altinho"
SRC = os.path.join(ROOT, "_stage0/3dm/ALL_PLANS_16-4-24.3dm")
S0 = os.path.join(ROOT, "_stage0")
OUT = os.path.join(S0, "stage18")
LIB_DIR = os.path.join(ROOT, "web/public/models/furniture")
WEB = os.path.join(ROOT, "web/public/data")
os.makedirs(OUT, exist_ok=True)

FMT = re.compile(r"\\[A-Za-z][^;]*;")
FLOORP = re.compile(r"(LOWER GROUND|UPPER GROUND|STILT|FIRST|SECOND|GROUND)\s*FLOOR\s*PLAN", re.I)
TYPES = {
    "A2/A3": (re.compile(r"TYPICAL\s+VILLA.*TYPE.*A2\s*&\s*A3", re.I), ["A2", "A3"]),
    "B-1": (re.compile(r"VILLA\s*TYPE\s*[-–]?\s*B1\b", re.I), ["B1"]),
    "C1-C4": (re.compile(r"VILLA\s*TYPE\s*[-–]?\s*C1\s*To\s*C4", re.I), ["C1", "C2", "C3", "C4"]),
    "E-1": (re.compile(r"VILLA\s*[-–]?\s*E1\b", re.I), ["E1"]),
    "B/D-shared": (re.compile(r"TYPICAL\s+UPWARD\s+VILLAS", re.I),
                   ["B2", "B3", "B4", "D1", "D2", "D3", "D4", "D5"]),
}
FALLBACK = {"A1": "A2/A3", "E2": "C1-C4", "E3": "C1-C4"}
ORDER = ["lowerGround", "ground", "upperGround", "stilt", "first", "second"]
FKEY = {"LOWER GROUND": "lowerGround", "UPPER GROUND": "upperGround", "STILT": "stilt",
        "FIRST": "first", "SECOND": "second", "GROUND": "ground"}
FH = 3.15
ELEM = re.compile(r"^(a1 walls|wall|walls|a1 column|rmaa?--?column|column|a5 jali|"
                  r"a5 glass|railling|railing|a1 railing)$", re.I)
# Stage 8 measured its origin from WALL LAYERS ONLY, via bounding-box mins, in a +/-17 m
# column band. Stage 13 measures from walls + columns + jali + glass + railings, via
# sampled curve points, in a +/-26 m band. Those origins are NOT the same point, so
# furniture x_m/y_m (stage 8 frame) cannot be fed straight into stage 13's frame —
# doing so shifts every item on the floor. Stage 13 did exactly that; this corrects it.
WALL_LAY = re.compile(r"^(a1 walls|wall|walls|rcc)$", re.I)

# library model -> footprint it occupies (w, d) at rotation 0, from the built GLBs
MODELS = {
    "sofa_3seat":   (2.60, 0.92), "sofa_2seat": (1.88, 0.92),
    "bed_double":   (1.96, 2.21), "bed_single": (1.16, 2.11),
    "wc":           (0.38, 0.63), "basin":      (1.10, 0.53),
    "dining_table": (2.20, 1.00),
    "modern_arm_chair_01": (0.82, 0.99), "dining_chair_02": (0.43, 0.58),
    "mid_century_lounge_chair": (1.01, 1.19),
    "modern_coffee_table_01": (0.60, 1.20), "modern_coffee_table_02": (1.20, 1.20),
    "coffee_table_round_01": (1.30, 1.30), "side_table_01": (0.55, 0.55),
    "modern_wooden_cabinet": (2.44, 0.52), "drawer_cabinet": (1.14, 0.49),
    "steel_frame_shelves_03": (2.35, 0.72), "wooden_display_shelves_01": (0.37, 1.08),
    "ceramic_vase_01": (0.20, 0.20), "ceramic_vase_02": (0.22, 0.22),
    "modern_ceiling_lamp_01": (0.43, 0.43),
    # sourced from BlenderKit, footprints measured by scripts/bl_ingest.py
    "sofa_cream": (2.61, 1.97),
    "armchair_cream": (0.81, 0.76),
    "armchair_boucle": (0.95, 0.94),
    "coffee_table_wood": (1.49, 1.19),
    "side_table_wood": (0.34, 0.30),
    "dining_table_wood": (1.60, 1.60),
    "dining_chair_leather": (0.52, 0.48),
    "bed_double_uph": (1.78, 2.03),
    "nightstand_wood": (0.51, 0.51),
    "wardrobe_wood": (2.40, 0.49),
    "tv_console_wood": (2.39, 0.33),
    "floor_lamp": (0.32, 0.32),
    "pendant_lamp": (0.45, 0.21),
    "plant_large": (1.64, 1.41),
    "rug_neutral": (2.74, 1.83),
}
# REJECTED after rendering the whole library in Cycles (scripts/bl_library_sheet.py).
# Reading glTF material graphs was misleading — coffee_table_wood measured light by
# that method and renders as a black disc — so every model is judged from a render.
#   armchair_boucle          black, with a missing-texture checkerboard
#   floor_lamp               a dark faceted column, not a lamp
#   pendant_lamp             scattered fragments, broken import
#   dining_table_wood        near-black round table; the scheme needs light+rectangular
#   coffee_table_wood        one material at baseColorFactor 0.0035 -> reads as a hole
#   bed_double_uph           pink floral bedspread
#   side_table_wood          a large shelf unit, not a side table
#   nightstand_wood          vintage blue-grey painted, wrong period
#   mid_century_lounge_chair, modern_arm_chair_01, modern_coffee_table_02   black leather / dark
REJECTED = {
    "armchair_boucle", "floor_lamp", "pendant_lamp", "dining_table_wood",
    "coffee_table_wood", "bed_double_uph", "side_table_wood", "nightstand_wood",
    "mid_century_lounge_chair", "modern_arm_chair_01", "modern_coffee_table_02",
    # second sourcing pass — rejected on the same rendered evidence
    "sofa_linen",          # a crumpled blob, not a sofa
    "sofa_sectional",      # a dark wheel; import is wrong
    "armchair_swivel",     # dark seat, office not residential
    "dining_chair_fabric", # black
    "table_lamp",          # green shade — the name gave no colour to filter on
    "artwork_canvas",      # pink
    "plant_small",         # a white box, no plant
    "towel_stack",         # unreadable rolled form
    "mirror_wall",         # renders as a black tray
}


def _library_footprints():
    """Measure every model's plan footprint from the library itself.

    MODELS was hand-maintained and drifted the moment new assets landed — placement
    died with KeyError: 'desk_wood' the first time the library grew. Measuring from
    the .glb files means the table can never disagree with what actually ships, and
    adding a model needs no code change.
    """
    import glob
    out = {}
    try:
        import trimesh
    except ImportError:
        return out
    for f in glob.glob(os.path.join(LIB_DIR, "*.glb")):
        name = os.path.basename(f)[:-4]
        try:
            e = trimesh.load(f, force="scene").extents      # glTF is Y-up
            out[name] = (round(float(e[0]), 2), round(float(e[2]), 2))
        except Exception:
            pass
    return out


# CAD category -> candidate models, LARGEST FIRST. The chooser takes the first that
# fits the drawn footprint. A single fixed model per category drops everything whose
# block is smaller than that model: mapping every 'table' to the 2.2 m dining table
# discarded all 50 of them.
MODELS.update(_library_footprints())

CANDIDATES = {
    "sofa":        ["sofa_cream", "sofa_3seat", "sofa_2seat", "armchair_wood",
                    "armchair_cream"],
    "table":       ["dining_table_oval", "dining_table", "desk_wood",
                    "coffee_table_marble", "coffee_table_oval",
                    "coffee_table_round_01", "modern_coffee_table_01", "side_table_01"],
    "wc":          ["wc"],
    "basin":       ["basin"],
    "bed_double":  ["bed_double"],
    "bed_single":  ["bed_single"],
    "counter":     ["wardrobe_wood", "tv_console_wood", "modern_wooden_cabinet",
                    "drawer_cabinet", "side_table_01"],
    # furniture-layer blocks are GROUP bounding boxes, not single items. Which piece
    # they represent depends on the ROOM, and the CAD block itself is anonymous
    # (names like "tytyt", "dfgfg"). rooms.json has no x/y, so a block cannot be tested
    # against a room polygon — but it does give each floor a composition, and that is
    # enough to stop a living-room set from becoming a bed.
    "_group_bedroom": ["bed_double", "wardrobe_wood", "bed_single", "desk_wood",
                       "armchair_wood", "armchair_cream", "drawer_cabinet",
                       "side_table_01"],
    "_group_living":  ["sofa_cream", "sofa_3seat", "plant_large", "sofa_2seat",
                       "armchair_wood", "armchair_cream", "coffee_table_marble",
                       "coffee_table_oval", "coffee_table_round_01",
                       "modern_coffee_table_01", "side_table_01"],
    "_group_service": ["tv_console_wood", "armchair_cream", "side_table_01"],
    # no room data for this floor: fall back to footprint alone, flagged low-confidence
    "_group_unknown": ["sofa_cream", "bed_double", "sofa_2seat",
                       "armchair_cream", "coffee_table_round_01", "side_table_01"],
}

BEDROOM_RX = re.compile(r"BED\s*ROOM|BEDROOM|WALK|DRESSING", re.I)
LIVING_RX = re.compile(r"LIVING|DINING|KITCHEN|FAMILY|DECK|VERANDAH|SWIMMING", re.I)
SERVICE_RX = re.compile(r"FOYER|PARKING|STAFF|SER\.|UTILITY|LIFT|POW", re.I)


def floor_character(rooms):
    """bedroom | living | service | unknown, from a floor's room names."""
    if not rooms:
        return "unknown"
    b = sum(1 for r in rooms if BEDROOM_RX.search(r))
    l = sum(1 for r in rooms if LIVING_RX.search(r))
    s = sum(1 for r in rooms if SERVICE_RX.search(r))
    if b == 0 and l == 0 and s == 0:
        return "unknown"
    if b >= l and b > 0:
        return "bedroom"
    if l > 0:
        return "living"
    return "service" if s > 0 else "unknown"

# A WC pan is ~0.36-0.42 wide by ~0.60-0.75 deep. Sanitary blocks materially bigger
# than that are showers, tubs or wet areas — there is no model for those, and turning
# a shower tray into a toilet is a visible error, so they are skipped and counted.
WC_MAX = (0.90, 0.85)


def clean(s):
    s = " ".join(str(s).replace("\\P", " ").split())
    return FMT.sub("", s).replace("{", "").replace("}", "").strip()


def fkey(t):
    u = t.upper()
    for k, v in FKEY.items():
        if k in u:
            return v
    return None


def segments(c):
    try:
        d = c.Domain
        a, b = c.PointAt(d.T0), c.PointAt(d.T1)
        L = math.hypot(b.X - a.X, b.Y - a.Y)
        n = max(1, min(40, int(L / 0.5)))
        pts = [c.PointAt(d.T0 + (d.T1 - d.T0) * i / n) for i in range(n + 1)]
    except Exception:
        return []
    out = []
    for i in range(len(pts) - 1):
        p0, p1 = (pts[i].X, pts[i].Y), (pts[i + 1].X, pts[i + 1].Y)
        if math.dist(p0, p1) > 0.12:
            out.append((p0, p1))
    return out


# ---- read CAD, reproduce stage 13's extent computation ---------------------
m = r.File3dm.Read(SRC)
layers = {i: (l.Name or "?") for i, l in enumerate(m.Layers)}
texts, elems, wall_bb = [], [], []
for o in m.Objects:
    try:
        g = o.Geometry
        lay = layers.get(o.Attributes.LayerIndex, "?")
        k = str(g.ObjectType).split(".")[-1]
        if k == "Annotation":
            s = clean(getattr(g, "PlainText", "") or "")
            p = g.Plane.Origin                       # BoundingBox is degenerate on text
            if s and math.isfinite(p.X) and abs(p.X) < 1e7:
                texts.append({"t": s, "x": p.X, "y": p.Y})
            continue
        bb = g.GetBoundingBox()
        if not bb:
            continue
        cx, cy = (bb.Min.X + bb.Max.X) / 2, (bb.Min.Y + bb.Max.Y) / 2
        if not math.isfinite(cx) or abs(cx) > 1e7:
            continue
        bw, bh = bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y
        # stage 8's origin basis: any geometry on a wall layer, bbox mins
        if WALL_LAY.match(lay.strip()):
            wall_bb.append({"x": cx, "y": cy, "w": bw, "h": bh})
        if k != "Curve" or not ELEM.search(lay.strip()):
            continue
        if max(bw, bh) > 18:
            continue                                  # grid line / sheet border
        segs = segments(g)
        if segs:
            elems.append({"segs": segs, "x": cx, "y": cy,
                          "wall": bool(WALL_LAY.match(lay.strip()))})
    except Exception:
        pass

extents = {}
for label, (rx, _u) in TYPES.items():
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
    per = {}
    for t in titles:
        fk = fkey(t["t"])
        if not fk:
            continue
        lo, hi = t["y"] - 1.5, t["y"] + 30
        sel = [e for e in elems if abs(e["x"] - cx0) < 26 and lo <= e["y"] <= hi]
        if len(sel) < 5:
            continue
        xs = [p[0] for e in sel for s in e["segs"] for p in s]
        ys = [p[1] for e in sel for s in e["segs"] for p in s]
        ox13, oy13 = min(xs), min(ys)
        ex, ey = max(xs) - ox13, max(ys) - oy13
        # stage 13 keeps the LARGER selection when a floor title repeats
        if fk in per and per[fk]["n"] >= len(sel):
            continue
        # stage 8's origin for the same floor, by stage 8's own predicate
        fw = [w for w in wall_bb if abs(w["x"] - cx0) < 17 and lo <= w["y"] <= hi
              and w["w"] < 25 and w["h"] < 25]
        if not fw:
            continue
        ox8 = min(w["x"] - w["w"] / 2 for w in fw)
        oy8 = min(w["y"] - w["h"] / 2 for w in fw)
        per[fk] = {"ex": ex, "ey": ey, "n": len(sel),
                   "dx": ox8 - ox13, "dy": oy8 - oy13,
                   "walls": [((a[0] - ox13, a[1] - oy13), (b[0] - ox13, b[1] - oy13))
                             for e in sel if e.get("wall") for a, b in e["segs"]]}
    if per:
        extents[label] = per
        print(f"{label:14} " + "  ".join(
            f"{k}:{v['ex']:.1f}x{v['ey']:.1f}(shift {v['dx']:+.2f},{v['dy']:+.2f})"
            for k, v in per.items()))


# ---- classify an item to a library model -----------------------------------
def norm_layer(l):
    l = (l or "").lower()
    return "sanitary" if "sanitary" in l else ("door" if "door" in l else "furn")


# ---- group composition -----------------------------------------------------
# A CAD furniture block is a GROUP bounding box, not one object: the commonest block
# in the drawing is 2.9 x 2.7 m, which is a whole seating arrangement. Placing one
# model per block left living floors with 14 pieces where the client's own
# Villa_B_Living_pool render shows about 25, and half the floor bare.
#
# Satellites are offsets in metres from the primary, in the block's own frame, and are
# only emitted when they still land inside the block footprint — so a group in a tight
# room degrades to just its primary rather than spilling through a wall.
COMPOSE = {
    "sofa_cream":     [("rug_neutral", 0.0, 0.95, 0.0), ("coffee_table_marble", 0.0, 1.35, 0.0),
                       ("plant_large", -1.55, -0.15, 0.0), ("ceramic_vase_02", -1.50, 0.95, 0.0)],
    "sofa_3seat":     [("rug_neutral", 0.0, 0.95, 0.0), ("coffee_table_round_01", 0.0, 1.30, 0.0),
                       ("plant_large", -1.55, -0.15, 0.0)],
    "sofa_2seat":     [("modern_coffee_table_01", 0.0, 1.20, 0.0)],
    "bed_double_x": [("side_table_01", -1.20, -0.85, 0.0), ("side_table_01", 1.20, -0.85, 0.0),
                       ("rug_neutral", 0.0, 1.30, 0.0)],
    "bed_double":     [("side_table_01", -1.20, -0.85, 0.0), ("side_table_01", 1.20, -0.85, 0.0)],
    "bed_single":     [("side_table_01", 0.85, -0.80, 0.0)],
    "dining_table": [("dining_chair_leather", -0.95, 0.0, math.pi/2),
                          ("dining_chair_leather", 0.95, 0.0, -math.pi/2),
                          ("dining_chair_leather", 0.0, -0.95, 0.0),
                          ("dining_chair_leather", 0.0, 0.95, math.pi)],
    "tv_console_wood": [("plant_large", 1.60, 0.0, 0.0)],
    "basin":          [("ceramic_vase_01", 0.42, 0.0, 0.0)],
}


def fits(model, w, d):
    """True if the model fits the CAD footprint at 0 or 90 degrees."""
    mw, md = MODELS[model]
    a, b = max(w, d), min(w, d)
    ma, mb = max(mw, md), min(mw, md)
    return ma <= a + 0.35 and mb <= b + 0.35      # 350 mm tolerance for CAD block padding


def _seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def _cross(ax, ay, bx, by, cx, cy, dx_, dy_):
    """True if segment AB properly intersects segment CD."""
    def side(px, py, qx, qy, rx, ry):
        return (qx - px) * (ry - py) - (qy - py) * (rx - px)
    d1 = side(cx, cy, dx_, dy_, ax, ay)
    d2 = side(cx, cy, dx_, dy_, bx, by)
    d3 = side(ax, ay, bx, by, cx, cy)
    d4 = side(ax, ay, bx, by, dx_, dy_)
    return ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0))


def same_room(ax, ay, bx, by, walls):
    """True when no wall lies between the two points.

    Clearance alone is not enough: a shower offset 1.35 m from a WC cleared every wall
    and landed in the BEDROOM next door, because open bedroom floor passes a distance
    test trivially. Rooms are not available as polygons — rooms.json carries areas but
    no coordinates — so the room boundary is enforced the only way the data allows: a
    straight line from the fixture to the candidate must not cross a wall.
    """
    for (wa, wb) in walls:
        if _cross(ax, ay, bx, by, wa[0], wa[1], wb[0], wb[1]):
            return False
    return True


def clear_of_walls(cx, cy, half, walls, need=0.10):
    """True when a footprint of radius `half` at (cx,cy) misses every wall.

    The CAD does not draw showers — the sanitary layer carries only small fixture
    outlines — so a shower has to be positioned rather than read off. Choosing a spot
    is only defensible if it can be shown not to sit inside a wall, which is what this
    tests. Candidates that fail are dropped rather than nudged.
    """
    for a, b in walls:
        if _seg_dist(cx, cy, a, b) < half + need:
            return False
    return True


def choose(cands, w, d):
    """First candidate that fits the drawn footprint; candidates are largest-first."""
    for c in cands:
        if c in REJECTED:
            continue
        if fits(c, w, d):
            return c
    return None


def pick(it, character="unknown"):
    """-> (model, inferred, reason). Never scales a model to fit its block."""
    cat = it["category"]
    if cat in ("door", "window", "opening_unnamed"):
        return None, False, "opening"
    w, d = it.get("w_m", 0), it.get("d_m", 0)

    if cat in CANDIDATES:
        m = choose(CANDIDATES[cat], w, d)
        return m, False, (None if m else f"no {cat} model fits {w:.1f}x{d:.1f}")

    if cat != "unidentified_block":
        return None, False, f"no model for {cat}"

    lay = norm_layer(it.get("layer"))
    if lay == "door":
        return None, False, "door block"
    if max(w, d) <= 0.15:
        return None, False, "degenerate footprint"   # block insertion point, no extent

    if lay == "sanitary":
        # Do NOT guess a WC from an unlabelled sanitary block — that tripled the toilet
        # count. But the LARGE ones are showers and tubs, and skipping all 38 of them is
        # why the restrooms read as a lone pan in open floor. Size decides: a 900 or
        # 1200 tray, or a 1700 bath.
        a, b = max(w, d), min(w, d)
        if a >= 1.45 and b >= 0.60:
            m = choose(["bathtub"], w, d)
            return m, True, (None if m else "tub-sized sanitary block, no model fits")
        if a > WC_MAX[0] or b > WC_MAX[1]:
            m = choose(["shower_1200", "shower_900"], w, d)
            return m, True, (None if m else "shower-sized sanitary block, no model fits")
        return None, True, "small unlabelled sanitary fixture (bidet/trap — no model)"

    # furniture layer: a group bounding box. Place the largest piece that fits,
    # preferring what belongs in a floor of this character.
    m = choose(CANDIDATES[f"_group_{character}"], w, d)
    return m, True, (None if m else f"no group model fits {w:.1f}x{d:.1f}")


furn = json.load(open(os.path.join(S0, "stage8", "furniture.json")))
mass = json.load(open(os.path.join(S0, "stage2", "massing.json")))
rooms = json.load(open(os.path.join(S0, "stage7", "rooms.json")))

# (type, floor) -> character, from the extracted room schedule
CHARACTER = {}
for tk, tv in rooms["types"].items():
    for f in tv["floors"]:
        CHARACTER[(tk, f["key"])] = floor_character([r["name"] for r in f["rooms"]])
print("\nfloor character:")
for (tk, fk), c in sorted(CHARACTER.items()):
    print(f"   {tk:14} {fk:12} {c}")

# How many of each big item a floor may hold, from the ROOM SCHEDULE rather than from
# how many anonymous blocks the drawing happens to carry. Without this every large
# block on a living floor became another sofa: one floor ended up with 8 sofas and
# another with 7 beds, which is the single thing that made the plates read as nonsense.
# A floor with one LIVING room gets one sofa group; two BED ROOMs get two beds.
# Sensible floor contents when the room schedule is silent. rooms.json is sparse —
# several floors extracted zero rooms — and a literal cap of 0 there demoted every
# sofa on the floor to an armchair, which is as wrong in the other direction.
DEFAULT_CAPS = {
    "living":  {"bed": 0, "sofa": 1, "dining": 1, "wardrobe": 1},
    "bedroom": {"bed": 2, "sofa": 0, "dining": 0, "wardrobe": 2},
    "service": {"bed": 0, "sofa": 1, "dining": 0, "wardrobe": 1},
    "unknown": {"bed": 1, "sofa": 1, "dining": 1, "wardrobe": 1},
}
# A demoted block becomes an armchair, but a floor does not want fifteen armchairs
# either — beyond this the block is simply dropped.
MAX_DEMOTED_PER_FLOOR = 4


def room_caps(label, fk, character):
    tv = rooms["types"].get(label)
    fl = None
    if tv:
        fl = next((f for f in tv["floors"] if f["key"] == fk), None)
    base = dict(DEFAULT_CAPS.get(character, DEFAULT_CAPS["unknown"]))
    if not fl or not fl.get("rooms"):
        return base
    names = [r["name"].upper() for r in fl["rooms"]]
    beds = sum(1 for n in names if "BED" in n)
    living = sum(1 for n in names if "LIVING" in n or "FAMILY" in n)
    dining = sum(1 for n in names if "DINING" in n or "KITCHEN" in n)
    # the schedule is authoritative where it has data, but never below the floor's
    # character default — a "living" floor gets at least one seating group
    return {
        "bed": max(beds, base["bed"]),
        "sofa": max(living, base["sofa"]),
        "dining": max(dining, base["dining"]),
        "wardrobe": max(beds, base["wardrobe"]),
    }


CLASS = {
    "bed": {"bed_double", "bed_single"},
    "sofa": {"sofa_cream", "sofa_3seat", "sofa_2seat"},
    "dining": {"dining_table_oval", "dining_table", "desk_wood"},
    "wardrobe": {"wardrobe_wood", "drawer_cabinet", "tv_console_wood"},
}
# what a block becomes once its class is full — smaller, still plausible in the room
DEMOTE = {
    "bed": ["armchair_wood", "armchair_cream", "side_table_01"],
    "sofa": ["armchair_wood", "armchair_cream", "coffee_table_marble", "side_table_01"],
    "dining": ["side_table_01"],
    "wardrobe": ["side_table_01"],
}


def class_of(model):
    for c, ms in CLASS.items():
        if model in ms:
            return c
    return None


placements, stats = [], collections.Counter()
skipped = collections.Counter()
demoted = collections.Counter()

for v in mass["villas"]:
    uid = v["unit_id"]
    label = next((L for L, (_, us) in TYPES.items() if uid in us), None) or FALLBACK.get(uid)
    tf = furn["types"].get(label)
    ex_map = extents.get(label)
    if not tf or not ex_map:
        continue
    floors = [f for f in ORDER if f in ex_map and f in tf.get("floors", {})]
    for idx, fk in enumerate(floors[:4]):
        ex, ey = ex_map[fk]["ex"], ex_map[fk]["ey"]
        dx, dy = ex_map[fk]["dx"], ex_map[fk]["dy"]   # stage 8 frame -> stage 13 frame
        dz = idx * FH
        character = CHARACTER.get((label, fk), "unknown")
        caps = room_caps(label, fk, character)
        used = collections.Counter()
        walls = ex_map[fk].get("walls", [])
        floor_taken = []
        for it in tf["floors"][fk]["items"]:
            model, inferred, reason = pick(it, character)
            if model is None:
                skipped[reason] += 1
                continue
            w, d = it.get("w_m", 0), it.get("d_m", 0)

            # enforce the room-schedule cap; demote rather than repeat
            cls = class_of(model)
            if cls and cls in caps:
                limit = caps[cls]
                if used[cls] >= limit:
                    alt = None
                    for cand in DEMOTE.get(cls, []):
                        if cand not in REJECTED and cand in MODELS and fits(cand, w, d):
                            alt = cand
                            break
                    if alt is None or used["_demoted"] >= MAX_DEMOTED_PER_FLOOR:
                        skipped[f"{cls} over room-schedule cap ({limit})"] += 1
                        continue
                    used["_demoted"] += 1
                    demoted[f"{model} -> {alt}"] += 1
                    model = alt
                    cls = class_of(model)
                if cls:
                    used[cls] += 1

            # stage 8 local -> stage 13 local
            x, y = it["x_m"] + dx, it["y_m"] + dy
            if not (0 <= x <= ex and 0 <= y <= ey):
                skipped["outside floor extent"] += 1
                continue
            mw, md = MODELS[model]
            # Use the block's REAL plan rotation where the drawing has one. Stage 8
            # discarded the InstanceReference transform, so orientation was being
            # inferred from whether the bounding box was wider than deep — which is
            # meaningless for a square-ish block and wrong for anything at 45 degrees.
            # 272 of 286 items carry a recovered angle; the rest keep the old guess.
            #
            # CAD is +x east / +y north; the scene maps Z = -y, mirroring the plan, so
            # a CCW plan angle becomes a CW rotation about the scene's up axis.
            if it.get("rot_deg") is not None:
                rot = -math.radians(it["rot_deg"])
                if (w >= d) != (mw >= md):
                    rot += math.pi / 2      # model's long axis differs from the block's
            else:
                rot = 0.0 if (w >= d) == (mw >= md) else math.pi / 2
            def emit(mname, ox, oy, extra_rot=0.0, satellite=False):
                mw2, md2 = MODELS[mname]
                rr = rot + extra_rot
                # offsets are given in the block's frame; rotate them with the block
                ca, sa = math.cos(rot), math.sin(rot)
                gx, gy = ox * ca - oy * sa, ox * sa + oy * ca
                placements.append({
                    "unit": uid, "type": label, "floor": fk, "floor_index": idx,
                    "model": mname,
                    "x": round(v["x_m"] + (x + gx) - ex / 2, 3),
                    "y": round(v["terrain_z_m"] + dz, 3),
                    "z": round(-v["y_m"] + ey / 2 - (y + gy), 3),
                    "rot_y": round(rr, 4),
                    "inferred": bool(inferred) or satellite,
                    "satellite": satellite,
                    "floor_character": character,
                    "cad_category": it["category"],
                    "cad_footprint_m": [round(w, 2), round(d, 2)],
                })
                stats[mname] += 1

            floor_taken.append((x, y))
            emit(model, 0.0, 0.0)

            # SHOWERS ARE NOT PLACED — built, tried, and withdrawn.
            #
            # A bathroom with only a pan in it does not read as a bathroom, so showers
            # were authored (scripts/author_bathroom.py) and offered beside each WC,
            # gated on clearing every wall AND on no wall lying between the WC and the
            # candidate. Both gates passed 82 of 82 times and the shower still landed
            # NEXT TO THE BED, because the bathroom partitions are not in the drawing
            # either: with no wall between the toilet and the bedroom, "same room" is
            # unprovable and open bedroom floor satisfies a clearance test trivially.
            #
            # A shower beside a bed is worse than no shower. The models stay in the
            # library for when the fabric has bathroom walls; the placement waits.
            if False and model == "wc" and "shower_900" in MODELS:
                sw, sd = MODELS["shower_900"]
                half = max(sw, sd) / 2
                for ox_, oy_ in ((1.35, 0.0), (-1.35, 0.0), (0.0, 1.35), (0.0, -1.35),
                                 (1.35, 1.35), (-1.35, 1.35)):
                    ca, sa = math.cos(rot), math.sin(rot)
                    gx, gy = ox_ * ca - oy_ * sa, ox_ * sa + oy_ * ca
                    cxw, cyw = x + gx, y + gy
                    if not (half < cxw < ex - half and half < cyw < ey - half):
                        continue
                    if not clear_of_walls(cxw, cyw, half, walls):
                        continue
                    if not same_room(x, y, cxw, cyw, walls):
                        continue
                    if any(math.hypot(cxw - fx, cyw - fy) < 1.15 for fx, fy in floor_taken):
                        continue
                    emit("shower_900", ox_, oy_, satellite=True)
                    floor_taken.append((cxw, cyw))
                                        break
            # satellites, only where they still sit inside the drawn block
            for sname, sx, sy, srot in COMPOSE.get(model, []):
                if sname not in MODELS:
                    continue
                sw, sd = MODELS[sname]
                if abs(sx) + sw / 2 > max(w, d) / 2 + 0.9:
                    continue
                if abs(sy) + sd / 2 > max(w, d) / 2 + 0.9:
                    continue
                emit(sname, sx, sy, srot, satellite=True)
            continue

            placements.append({
                "unit": uid, "type": label, "floor": fk, "floor_index": idx,
                "model": model,
                "x": round(v["x_m"] + x - ex / 2, 3),
                "y": round(v["terrain_z_m"] + dz, 3),
                "z": round(-v["y_m"] + ey / 2 - y, 3),
                "rot_y": round(rot, 4),
                "inferred": bool(inferred),
                "floor_character": character,
                "cad_category": it["category"],
                "cad_footprint_m": [round(w, 2), round(d, 2)],
            })
            stats[model] += 1

by_unit = collections.Counter(p["unit"] for p in placements)
print(f"\nplacements: {len(placements)} across {len(by_unit)}/19 villas")
print(f"  inferred from unclassified CAD blocks: {sum(1 for p in placements if p['inferred'])}")
print("\nby model:")
for k, n in stats.most_common():
    print(f"   {k:28} {n}")
if demoted:
    print("\ndemoted (class already satisfied by the room schedule):")
    for k, n in demoted.most_common(8):
        print(f"   {k:44} {n}")
print("\nskipped:")
for k, n in skipped.most_common(10):
    print(f"   {str(k):32} {n}")

out = {
    "frame": "world metres, +x east / +y up / -z north; matches villas-interior.glb",
    "method": "stage 13 transform chain reproduced; extents recomputed from CAD with "
              "stage 13's selection predicate",
    "models": {k: {"footprint_m": list(v)} for k, v in MODELS.items()},
    "counts": {"placements": len(placements), "villas": len(by_unit),
               "inferred": sum(1 for p in placements if p["inferred"])},
    "placements": placements,
}
json.dump(out, open(os.path.join(OUT, "placement.json"), "w"), indent=1)
json.dump(out, open(os.path.join(WEB, "furniture-placement.json"), "w"))
sz = os.path.getsize(os.path.join(WEB, "furniture-placement.json")) / 1024
print(f"\nwrote furniture-placement.json ({sz:.0f} KB)")
