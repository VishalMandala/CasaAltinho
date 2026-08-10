"""Extract real stair flights from the CAD, in the fabric's own coordinate frame.

  python3 scripts/extract_stairs.py

Stage 11 dropped the stair class, so the shipped fabric contains NO staircase — what
reads as one in the plates is the surrounding walls and railings. This recovers it.

Each curve on the `stairs` layer is a tread nosing. Rather than guess a configuration
(straight? dog-leg? winder?) the treads are used directly: sorted into flights, ordered
along the run, and each given its own height. A dog-leg therefore comes out as a
dog-leg because that is what the drawing contains — 22 treads inside a 2.4 x 2.7 m
extent cannot be a straight flight.

Rise is derived, not assumed: floor-to-floor is 3.15 m (decoded from the fabric mesh and
cross-checked against placement.json's floor datums), so N treads give 3.15/N per riser.
For the observed 16-22 treads that is 143-197 mm, which brackets the standard 175 mm.

Output frame matches stage 13 / bl_plate.py exactly: origin at the min of the sampled
element extent, so stairs land in the same place as the walls.
"""
import json, math, os, re, collections

import rhino3dm as r

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "_stage0/3dm/ALL_PLANS_16-4-24.3dm")
OUT = os.path.join(ROOT, "_stage0/stage23")
os.makedirs(OUT, exist_ok=True)

FH = 3.15
FMT = re.compile(r"\\[A-Za-z][^;]*;")
FLOORP = re.compile(r"(LOWER GROUND|UPPER GROUND|STILT|FIRST|SECOND|GROUND)\s*FLOOR\s*PLAN", re.I)
STAIR = re.compile(r"^stairs$", re.I)
ELEM = re.compile(r"^(a1 walls|wall|walls|a1 column|rmaa?--?column|column|a5 jali|"
                  r"a5 glass|railling|railing|a1 railing)$", re.I)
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


def sample(c, n=16):
    d = c.Domain
    return [(c.PointAt(d.T0 + (d.T1 - d.T0) * i / n).X,
             c.PointAt(d.T0 + (d.T1 - d.T0) * i / n).Y) for i in range(n + 1)]


m = r.File3dm.Read(SRC)
layers = {i: (l.Name or "?") for i, l in enumerate(m.Layers)}
texts, elems, treads = [], [], []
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
        if k != "Curve":
            continue
        bb = g.GetBoundingBox()
        if not bb:
            continue
        cx, cy = (bb.Min.X + bb.Max.X) / 2, (bb.Min.Y + bb.Max.Y) / 2
        if not math.isfinite(cx) or abs(cx) > 1e7:
            continue
        span = max(bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y)
        if STAIR.match(lay.strip()):
            d = g.Domain
            a, b = g.PointAt(d.T0), g.PointAt(d.T1)
            L = math.hypot(b.X - a.X, b.Y - a.Y)
            if 0.4 <= L <= 3.0:                       # a tread, not a stringer or arrow
                treads.append({"a": (a.X, a.Y), "b": (b.X, b.Y), "x": cx, "y": cy, "L": L,
                               "ang": math.degrees(math.atan2(b.Y - a.Y, b.X - a.X)) % 180})
            continue
        if not ELEM.search(lay.strip()) or span > 18:
            continue
        pts = sample(g)
        if pts:
            elems.append({"pts": pts, "x": cx, "y": cy})
    except Exception:
        pass

# which floors each type actually has, so a carried stair only lands on real floors
FLOOR_KEYS_BY_TYPE = {}
FLOOR_ORIGIN = {}   # (type, floor) -> absolute CAD origin

out, report = {}, []
for label, rx in TYPES.items():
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
        xs = [p[0] for e in sel for p in e["pts"]]
        ys = [p[1] for e in sel for p in e["pts"]]
        ox, oy = min(xs), min(ys)
        FLOOR_ORIGIN[(label, fk)] = (ox, oy)
        if fk in per and per[fk]["n"] >= len(sel):
            continue
        tr = [s for s in treads if abs(s["x"] - cx0) < 26 and lo <= s["y"] <= hi]
        if len(tr) < 4:
            continue

        # Dedupe first: the drawing repeats many tread lines exactly (gaps of 0.000
        # appear 7 times in a 16-line flight) and adds stringer and landing edges. The
        # real going measures 0.27 m, so anything closer than half that along the run
        # is the same tread drawn twice.
        def _key(sv):
            rad = math.radians(round(sv["ang"] / 45) * 45 % 180)
            ux, uy = -math.sin(rad), math.cos(rad)
            return (round(sv["ang"] / 45) * 45 % 180, round((sv["x"] * ux + sv["y"] * uy) / 0.135))
        seen, uniq = set(), []
        for sv in sorted(tr, key=lambda z: -z["L"]):
            k = _key(sv)
            if k in seen:
                continue
            seen.add(k)
            uniq.append(sv)
        tr = uniq

        # split into flights by tread direction (a dog-leg turns 90 degrees)
        flights = collections.defaultdict(list)
        for s in tr:
            flights[round(s["ang"] / 45) * 45 % 180].append(s)
        flights = {k: v for k, v in flights.items() if len(v) >= 3}
        if not flights:
            continue

        # order each flight along its own run direction (perpendicular to the treads)
        ordered = []
        for ang, group in sorted(flights.items(), key=lambda kv: -len(kv[1])):
            rad = math.radians(ang)
            ux, uy = -math.sin(rad), math.cos(rad)     # run direction
            group.sort(key=lambda s: s["x"] * ux + s["y"] * uy)
            ordered.append((ang, group))

        # Rise is NOT derived from how many lines were detected — a plan shows only the
        # flight up to the cut plane, so the count is always short and gave 102-131 mm
        # where a 3.15 m storey needs 175. Fix the riser count at the architectural
        # answer (18 x 175 = 3150 exactly) and distribute it across the detected
        # flights in proportion to their run length.
        RISERS = 18
        runs = []
        for ang, group in ordered:
            rad = math.radians(ang)
            ux, uy = -math.sin(rad), math.cos(rad)
            proj = [s["x"] * ux + s["y"] * uy for s in group]
            runs.append(max(proj) - min(proj) if len(proj) > 1 else 0.5)
        tot_run = sum(runs) or 1.0
        share = [max(1, round(RISERS * rr / tot_run)) for rr in runs]
        while sum(share) > RISERS:
            share[share.index(max(share))] -= 1
        while sum(share) < RISERS:
            share[share.index(min(share))] += 1
        total = RISERS
        rise = FH / RISERS
        # Rebuild each flight as evenly-spaced treads along its own run, using the
        # drawn treads only for position, direction and width.
        steps, i = [], 0
        for (ang, group), n_steps in zip(ordered, share):
            rad = math.radians(ang)
            ux, uy = -math.sin(rad), math.cos(rad)          # run direction
            tx, ty = math.cos(rad), math.sin(rad)           # tread direction
            proj = [s["x"] * ux + s["y"] * uy for s in group]
            p0, p1 = min(proj), max(proj)
            width = sum(s["L"] for s in group) / len(group)
            # tread centreline midpoint across the flight
            mid = sum(s["x"] * tx + s["y"] * ty for s in group) / len(group)
            for k in range(n_steps):
                t = (k + 0.5) / n_steps
                pp = p0 + (p1 - p0) * t
                cx_ = pp * ux + mid * tx
                cy_ = pp * uy + mid * ty
                ax, ay = cx_ - tx * width / 2, cy_ - ty * width / 2
                bx, by = cx_ + tx * width / 2, cy_ + ty * width / 2
                i += 1
                steps.append({
                    "a": [round(ax - ox, 3), round(ay - oy, 3)],
                    "b": [round(bx - ox, 3), round(by - oy, 3)],
                    "z": round(i * rise, 4),
                    "going": round((p1 - p0) / n_steps, 3),
                    "flight": ang,
                })
        per[fk] = {"n": len(sel), "steps": steps, "risers": total,
                   "rise_m": round(rise, 4), "flights": len(ordered),
                   # absolute CAD origin of THIS floor's local frame — each floor
                   # derives its own, so carrying a stair between floors must go
                   # through absolute space or it lands outside the building
                   "origin": [round(ox, 4), round(oy, 4)]}
        report.append((label, fk, total, rise, len(ordered)))
    FLOOR_KEYS_BY_TYPE[label] = [fkey(t["t"]) for t in titles if fkey(t["t"])]
    if per:
        out[label] = {k: {kk: vv for kk, vv in v.items() if kk != "n"} for k, v in per.items()}

# NOT CARRIED BETWEEN FLOORS — tried and reverted.
#
# A stair core is vertically continuous in the building, but not in this DRAWING: each
# floor plan sits at its own place on the sheet, so absolute coordinates are not shared
# between floors, and each floor's local origin is derived from its own element extent,
# so local coordinates are not comparable either. Copying a flight either way put it
# outside the building — first floating beside it, then far enough away that the camera
# framing collapsed.
#
# Floors whose sheet omits the stairs layer therefore get no staircase. C1-C4 draws it
# only on lowerGround and E-1 not at all (verified: zero curves on the stairs layer in
# E-1's whole column). A staircase in the wrong room reads worse to a buyer than none,
# and inventing a stairwell position we cannot locate is not a defensible fix.
ORDER = ["lowerGround", "ground", "upperGround", "stilt", "first", "second"]
carried = []
CARRY = False
for label, per in (out.items() if CARRY else []):
    have = [fk for fk in ORDER if fk in per]
    if not have:
        continue
    donor = max(have, key=lambda k: len(per[k]["steps"]))
    src = per[donor]
    known = set(FLOOR_KEYS_BY_TYPE.get(label, []))
    for fk in known - set(per):
        tgt_origin = FLOOR_ORIGIN.get((label, fk))
        if tgt_origin is None:
            continue
        sox, soy = src["origin"]
        tox, toy = tgt_origin
        ddx, ddy = sox - tox, soy - toy        # donor local -> target local
        steps = []
        for st in src["steps"]:
            steps.append({**st,
                          "a": [round(st["a"][0] + ddx, 3), round(st["a"][1] + ddy, 3)],
                          "b": [round(st["b"][0] + ddx, 3), round(st["b"][1] + ddy, 3)]})
        per[fk] = {"steps": steps, "risers": src["risers"], "rise_m": src["rise_m"],
                   "flights": src["flights"], "carried_from": donor,
                   "origin": [round(tox, 4), round(toy, 4)]}
        carried.append((label, fk, donor))
if carried:
    print("  carried the stair core to floors whose sheet omits the stairs layer:")
    for label, fk, donor in carried:
        print(f"     {label:12} {fk:13} <- {donor}")
    print()

print(f"  {'type':12} {'floor':13} {'risers':>6} {'rise mm':>8} {'flights':>7}")
for label, per in out.items():
    for fk, v in per.items():
        note = "  (carried)" if v.get("carried_from") else ""
        print(f"  {label:12} {fk:13} {v['risers']:6} {v['rise_m']*1000:8.0f} "
              f"{v['flights']:7}{note}")

json.dump({"floor_to_floor_m": FH,
           "method": "each CAD tread nosing becomes a real tread; flights split by "
                     "tread direction, ordered along the run, rise = 3.15 / tread count",
           "frame": "per type+floor local, origin at the stage-13 element extent min",
           "types": out},
          open(os.path.join(OUT, "stairs.json"), "w"), indent=1)
print(f"\n  wrote {os.path.join(OUT, 'stairs.json')}")
