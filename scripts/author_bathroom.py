"""Author the bathroom pieces no library carries in a usable form.

  python3 scripts/author_bathroom.py

The restrooms did not read as restrooms because a WC standing alone in open floor is
not a bathroom. The drawing marks the missing pieces — 38 sanitary blocks larger than a
WC pan — and placement was skipping every one of them because there was no model to put
there. They are the showers, tubs and vanities.

BlenderKit's shower results were a single dark panel, so these are authored instead:
a tray, a glass screen and a mixer are simple enough that procedural geometry beats a
mismatched download, and it guarantees the scheme's palette.

Sizes are standard sanitaryware, not invented: shower tray 900 and 1200 mm, upstand
40 mm, screen 1950 mm tall in 8 mm glass, bath 1700 x 750 x 550, towel rail at 1100.
"""
import json, math, os

import numpy as np
import trimesh
from trimesh.visual.material import PBRMaterial

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "web/public/models/furniture")
S0 = os.path.join(ROOT, "_stage0/stage24")
os.makedirs(OUT, exist_ok=True)
os.makedirs(S0, exist_ok=True)

# palette, consistent with the interior extraction
CERAMIC = (0.949, 0.949, 0.941)
STONE = (0.804, 0.773, 0.718)
CHROME = (0.780, 0.792, 0.800)
GLASS = (0.910, 0.949, 0.933)
SLATE = (0.231, 0.251, 0.267)


def mat(rgb, rough=0.5, metal=0.0, alpha=1.0):
    m = PBRMaterial(baseColorFactor=[*rgb, alpha],
                    roughnessFactor=float(rough), metallicFactor=float(metal))
    return m


def box(ex, ey, ez, c=(0, 0, 0)):
    b = trimesh.creation.box(extents=[ex, ey, ez])
    b.apply_translation(c)
    return b


def rbox(ex, ey, ez, r, c=(0, 0, 0)):
    r = min(r, ex / 2 - 1e-4, ey / 2 - 1e-4, ez / 2 - 1e-4)
    if r <= 1e-4:
        return box(ex, ey, ez, c)
    pts = []
    for sx in (-(ex / 2 - r), ex / 2 - r):
        for sy in (-(ey / 2 - r), ey / 2 - r):
            for sz in (-(ez / 2 - r), ez / 2 - r):
                s = trimesh.creation.icosphere(subdivisions=2, radius=r)
                s.apply_translation([sx, sy, sz])
                pts.append(s.vertices)
    h = trimesh.Trimesh(vertices=np.vstack(pts)).convex_hull
    h.apply_translation(c)
    return h


def cyl(rad, h, c=(0, 0, 0), axis="y", sections=20):
    m = trimesh.creation.cylinder(radius=rad, height=h, sections=sections)
    if axis == "y":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [1, 0, 0]))
    elif axis == "x":
        m.apply_transform(trimesh.transformations.rotation_matrix(math.pi / 2, [0, 1, 0]))
    m.apply_translation(c)
    return m


def build(parts, name):
    sc = trimesh.Scene()
    groups = {}
    for msh, rgb, ro, me, al in parts:
        groups.setdefault((rgb, ro, me, al), []).append(msh)
    for i, ((rgb, ro, me, al), ms) in enumerate(groups.items()):
        g = trimesh.util.concatenate(ms) if len(ms) > 1 else ms[0]
        g.visual = trimesh.visual.TextureVisuals(material=mat(rgb, ro, me, al))
        sc.add_geometry(g, node_name=f"{name}_{i}", geom_name=f"{name}_{i}")
    dst = os.path.join(OUT, f"{name}.glb")
    sc.export(dst)
    return {"file": f"/models/furniture/{name}.glb", "bytes": os.path.getsize(dst),
            "faces": sum(len(g.faces) for g in sc.geometry.values()),
            "extents_m": [round(float(x), 3) for x in sc.extents]}


def shower(w=0.90, d=0.90):
    """Tray, upstand, two glass panels, mixer and head. Screen on the two open sides."""
    TRAY, SCREEN = 0.04, 1.95
    p = []
    p.append((box(w, TRAY, d, (0, TRAY / 2, 0)), STONE, 0.35, 0.0, 1.0))
    # low upstand so the tray reads as a tray, not a tile
    for sx, sz, ex_, ez_ in ((0, -d / 2 + 0.02, w, 0.04), (-w / 2 + 0.02, 0, 0.04, d)):
        p.append((box(ex_, 0.06, ez_, (sx, TRAY + 0.03, sz)), STONE, 0.35, 0.0, 1.0))
    # glass on the two exposed sides
    p.append((box(w, SCREEN, 0.008, (0, TRAY + SCREEN / 2, d / 2)), GLASS, 0.05, 0.0, 0.22))
    p.append((box(0.008, SCREEN, d, (w / 2, TRAY + SCREEN / 2, 0)), GLASS, 0.05, 0.0, 0.22))
    # frame posts
    for cx, cz in ((w / 2, d / 2), (-w / 2, d / 2), (w / 2, -d / 2)):
        p.append((box(0.03, SCREEN, 0.03, (cx, TRAY + SCREEN / 2, cz)), SLATE, 0.35, 0.0, 1.0))
    # riser rail and head on the closed corner
    p.append((cyl(0.014, 1.05, (-w / 2 + 0.09, TRAY + 0.95, -d / 2 + 0.09)), CHROME, 0.2, 0.95, 1.0))
    head = cyl(0.10, 0.02, (-w / 2 + 0.09, TRAY + 1.92, -d / 2 + 0.22))
    p.append((head, CHROME, 0.2, 0.95, 1.0))
    arm = cyl(0.015, 0.16, (-w / 2 + 0.09, TRAY + 1.92, -d / 2 + 0.16), axis="x")
    arm.apply_transform(trimesh.transformations.rotation_matrix(
        math.pi / 2, [0, 1, 0], (-w / 2 + 0.09, TRAY + 1.92, -d / 2 + 0.16)))
    p.append((arm, CHROME, 0.2, 0.95, 1.0))
    return p


def bathtub(w=1.70, d=0.75):
    H = 0.55
    p = []
    p.append((rbox(w, H, d, 0.05, (0, H / 2, 0)), CERAMIC, 0.12, 0.0, 1.0))
    # inner well, sunk so the rim reads
    p.append((rbox(w - 0.16, 0.30, d - 0.16, 0.06, (0, H - 0.12, 0)), CERAMIC, 0.10, 0.0, 1.0))
    p.append((cyl(0.02, 0.26, (-w / 2 + 0.12, H + 0.10, 0)), CHROME, 0.18, 0.95, 1.0))
    return p


def towel_rail(w=0.60):
    p = []
    for sx in (-w / 2, w / 2):
        p.append((box(0.03, 0.03, 0.10, (sx, 1.10, -0.05)), CHROME, 0.2, 0.95, 1.0))
    p.append((cyl(0.012, w, (0, 1.10, 0), axis="x"), CHROME, 0.2, 0.95, 1.0))
    # a folded towel, so the rail is legible at plate scale
    p.append((rbox(0.30, 0.36, 0.06, 0.02, (0, 0.94, 0.03)), (0.925, 0.910, 0.878),
              0.85, 0.0, 1.0))
    return p


ITEMS = [
    ("shower_900", shower, {"w": 0.90, "d": 0.90}, "sanitary"),
    ("shower_1200", shower, {"w": 1.20, "d": 0.90}, "sanitary"),
    ("bathtub", bathtub, {}, "sanitary"),
    ("towel_rail", towel_rail, {}, "sanitary"),
]

manifest = {}
for name, fn, kw, cat in ITEMS:
    parts = fn(**kw)
    r = build(parts, name)
    lo = min(float(m.bounds[0][1]) for m, *_ in parts)
    r.update({"category": cat, "floor_y": round(lo, 4)})
    manifest[name] = r
    e = r["extents_m"]
    flag = "" if abs(lo) < 0.005 else f"  FLOATING {lo*1000:+.0f}mm"
    print(f"  {name:14} {r['bytes']/1024:6.0f} KB  {r['faces']:6} faces  "
          f"{e[0]:.2f} x {e[1]:.2f} x {e[2]:.2f} m{flag}")

json.dump({"method": "authored sanitaryware; standard sizes (tray 900/1200, screen 1950 "
                     "in 8 mm glass, bath 1700x750x550, rail at 1100)",
           "why": "the drawing marks 38 sanitary blocks larger than a WC pan and "
                  "placement skipped every one for want of a model; BlenderKit's "
                  "shower results were a single dark panel",
           "items": manifest}, open(os.path.join(S0, "bathroom.json"), "w"), indent=1)
print(f"\n  {len(manifest)} pieces -> {OUT}")
