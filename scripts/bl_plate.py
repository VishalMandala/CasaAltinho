"""Dollhouse cutaway plate — Casa Altinho, Cycles.

  /Applications/Blender.app/Contents/MacOS/Blender -b --python bl_plate.py -- \
      --unit B1 --floor first --samples 256 --scale 1 --out /tmp/plate.png

TECHNIQUE. Loose-part deletion by min-Z, NOT bisect. The fabric looks like one merged
mesh but is 359-813 independent closed 8-vertex boxes sharing no vertices, so each
element can be classified and dropped individually. Bisect was the first attempt and is
wrong twice over: it slices the furniture along the same plane, and the fill n-gon
interpolates COLOR_0 across the cut so wall tops render as the wrong material.

Boxes are consecutive: vertices [8i:8i+8] and triangles [12i:12i+12] form box i. That is
asserted at load, with a connected-component fallback if a future export breaks it.

CEILING OCCLUDER. The slab above the displayed floor is deleted from camera rays but
kept for every other ray type. Deleting it outright floods the room with sky and
collapses the warm/cool split that the approved renders show (interior ceiling R/B 1.33
against sky 0.945).

Datums, decoded from the mesh: floor-to-floor 3.15, wall 2.85, slab 0.18,
FFL 0/3.15/6.30/9.45, cut at FFL+2.95.
"""
import argparse, json, math, os, sys
from collections import defaultdict

import bpy
import bmesh
from mathutils import Vector, Matrix

ROOT = "/Users/vijeethrao/Projects/Vishal/Projects/Casa Altinho"
FABRIC = os.path.join(ROOT, "_stage0/stage13/villas-interior.glb")
# Blender's glTF importer decodes Draco natively, so the shipped library is read
# directly rather than keeping a decompressed second copy in sync.
PLAIN = os.path.join(ROOT, "web/public/models/furniture")
PLACE = os.path.join(ROOT, "_stage0/stage18/placement.json")
STAIRS = os.path.join(ROOT, "_stage0/stage23/stairs.json")

FH, WALL_H, SLAB = 3.15, 2.85, 0.18
CUT_ABOVE_FFL = 2.95

# COLOR_0 -> (element, cycles material). Heights disambiguate where colours are close.
ELEMENTS = [
    ((0.910, 0.890, 0.859), 2.85, "wall"),
    ((0.808, 0.784, 0.745), 0.18, "slab_edge"),
    ((0.808, 0.788, 0.753), 0.18, "floor"),
    ((0.275, 0.290, 0.306), 1.05, "railing"),
    ((0.588, 0.745, 0.804), 2.40, "glass"),
    ((0.769, 0.753, 0.698), 2.60, "jali"),
    ((0.839, 0.816, 0.776), 2.95, "column"),
]

# Interior palette, de-lit authored albedo sampled from the approved 2022 renders.
# (base sRGB, roughness, metallic, coat weight, coat roughness, alpha)
MATS = {
    "wall":      ((0.929, 0.906, 0.863), 0.90, 0.0, 0.00, 0.00, 1.0),   # #EDE7DC
    "ceiling":   ((0.957, 0.949, 0.929), 0.95, 0.0, 0.00, 0.00, 1.0),   # #F4F2ED
    "floor":     ((0.706, 0.678, 0.643), 0.10, 0.0, 0.25, 0.05, 1.0),   # #B4ADA4 marble
    "slab_edge": ((0.929, 0.906, 0.863), 0.90, 0.0, 0.00, 0.00, 1.0),
    "railing":   ((0.125, 0.133, 0.145), 0.35, 0.0, 0.00, 0.00, 1.0),   # #202225
    "glass":     ((0.910, 0.941, 0.925), 0.02, 0.0, 0.00, 0.00, 0.08),
    "jali":      ((0.365, 0.431, 0.443), 0.78, 0.0, 0.00, 0.00, 1.0),
    "column":    ((0.957, 0.949, 0.929), 0.85, 0.0, 0.00, 0.00, 1.0),
    "wall_ext":  ((0.929, 0.906, 0.863), 0.90, 0.0, 0.00, 0.00, 1.0),
    "wall_int":  ((0.937, 0.918, 0.878), 0.90, 0.0, 0.00, 0.00, 1.0),
    "stub":      ((0.929, 0.906, 0.863), 0.90, 0.0, 0.00, 0.00, 1.0),
    "stair":     ((0.812, 0.776, 0.718), 0.55, 0.0, 0.10, 0.20, 1.0),   # honed stone
}


def argv():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--unit", default="B1")
    p.add_argument("--floor", default="first")
    p.add_argument("--samples", type=int, default=256)
    p.add_argument("--scale", type=int, default=1, help="supersample factor")
    p.add_argument("--exposure", type=float, default=1.2)
    p.add_argument("--pitch", type=float, default=55.0,
                   help="camera pitch below horizontal; steeper sees over partitions")
    p.add_argument("--low-wall", type=float, default=1.10,
                   help="height internal partitions are cut to; 0 disables")
    p.add_argument("--out", default="/tmp/plate.png")
    p.add_argument("--save-blend", default="")
    return p.parse_args(a)


def nearest_element(rgb, height):
    best, bd = None, 1e9
    for c, h, name in ELEMENTS:
        d = sum((a - b) ** 2 for a, b in zip(rgb, c)) + (0.02 if abs(h - height) > 0.25 else 0)
        if d < bd:
            bd, best = d, name
    return best


def mat(name):
    key = name if name in MATS else "wall"
    rgb, rough, metal, cw, cr, alpha = MATS[key]
    m = bpy.data.materials.new(f"CA_{name}")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*rgb, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    for k, v in (("Coat Weight", cw), ("Coat Roughness", cr)):
        if k in b.inputs:
            b.inputs[k].default_value = v
    if alpha < 1.0:
        if "Transmission Weight" in b.inputs:
            b.inputs["Transmission Weight"].default_value = 1.0
        if "IOR" in b.inputs:
            b.inputs["IOR"].default_value = 1.52
        m.use_backface_culling = False
    return m


def split_boxes(obj):
    """-> list of (face_indices, min_z, mean_rgb). Boxes are consecutive 8-vertex groups."""
    me = obj.data
    nv, nf = len(me.vertices), len(me.polygons)
    col_layer = me.color_attributes[0] if me.color_attributes else None
    cols = None
    if col_layer:
        n = len(col_layer.data)
        buf = [0.0] * (n * 4)
        col_layer.data.foreach_get("color", buf)
        cols = (buf, col_layer.domain)

    mw = obj.matrix_world
    zs = [(mw @ v.co).z for v in me.vertices]

    if nv % 8 == 0 and nf == (nv // 8) * 12:
        nbox = nv // 8
        world = [mw @ v.co for v in me.vertices]
        out = []
        for i in range(nbox):
            vi0 = i * 8
            pts = world[vi0:vi0 + 8]
            zmin = min(p.z for p in pts)
            zmax = max(p.z for p in pts)
            cxy = (sum(p.x for p in pts) / 8, sum(p.y for p in pts) / 8)
            if cols:
                buf, domain = cols
                if domain == "POINT":
                    idx = list(range(vi0, vi0 + 8))
                else:  # CORNER
                    idx = list(range(i * 12 * 3, (i + 1) * 12 * 3))
                rgb = tuple(sum(buf[j * 4 + k] for j in idx) / len(idx) for k in range(3))
            else:
                rgb = (0.9, 0.9, 0.9)
            out.append((list(range(i * 12, (i + 1) * 12)), zmin, zmax, cxy, rgb))
        return out, True

    # fallback: real connected-component walk
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    seen, comps = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        stack, group = [f], []
        seen.add(f.index)
        while stack:
            cur = stack.pop(); group.append(cur.index)
            for e in cur.edges:
                for nb in e.link_faces:
                    if nb.index not in seen:
                        seen.add(nb.index); stack.append(nb)
        comps.append(group)
    out = []
    for g in comps:
        vids = {v.index for fi in g for v in bm.faces[fi].verts}
        pts = [mw @ me.vertices[i].co for i in vids]
        out.append((g, min(p.z for p in pts), max(p.z for p in pts),
                    (sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts)),
                    (0.9, 0.9, 0.9)))
    bm.free()
    return out, False


def box_centre_xy(zs_unused, verts, mw, i):
    """World-space XY centre of consecutive box i."""
    pts = [mw @ verts[j].co for j in range(i * 8, i * 8 + 8)]
    return (sum(p.x for p in pts) / 8, sum(p.y for p in pts) / 8)


def cut_walls_low(obj, z_top):
    """Cut partitions down to z_top and cap them.

    The standard dollhouse move: at full 2.85 m every partition is a blinker and the
    plan is unreadable from any camera that is not directly overhead. Capped with Fill
    so the cut edge reads as a wall top rather than an open shell.
    """
    me = obj.data
    bm = bmesh.new(); bm.from_mesh(me)
    mw = obj.matrix_world
    co_local = mw.inverted() @ Vector((0, 0, z_top))
    no_local = (mw.inverted().to_3x3().transposed() @ Vector((0, 0, 1))).normalized()
    res = bmesh.ops.bisect_plane(
        bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        plane_co=co_local, plane_no=no_local, clear_outer=True, clear_inner=False)
    edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    if edges:
        bmesh.ops.edgeloop_fill(bm, edges=edges)
    bm.to_mesh(me); bm.free(); me.update()


def build_envelope(x0, y0, x1, y1, z_base, height, thick=0.20, name="wall_envelope"):
    """Generate the perimeter wall the CAD never contained.

    The drawings carry ~38 m of wall per floor against a ~51 m footprint perimeter, so
    the building envelope is genuinely absent — there is not enough linework to close
    it, let alone partition rooms. The floor plate IS the footprint, so a wall standing
    on its boundary is architecturally correct rather than invented.

    Built inward from the plate edge so it never coincides with a surviving CAD wall
    face, which would z-fight.
    """
    verts, faces = [], []

    def box(ax, ay, bx, by):
        i = len(verts)
        z0, z1 = z_base, z_base + height
        verts.extend([(ax, ay, z0), (bx, ay, z0), (bx, by, z0), (ax, by, z0),
                      (ax, ay, z1), (bx, ay, z1), (bx, by, z1), (ax, by, z1)])
        faces.extend([(i, i+1, i+2), (i, i+2, i+3),           # bottom
                      (i+4, i+6, i+5), (i+4, i+7, i+6),       # top
                      (i, i+4, i+5), (i, i+5, i+1),
                      (i+1, i+5, i+6), (i+1, i+6, i+2),
                      (i+2, i+6, i+7), (i+2, i+7, i+3),
                      (i+3, i+7, i+4), (i+3, i+4, i)])

    t = thick
    box(x0, y0, x1, y0 + t)          # south
    box(x0, y1 - t, x1, y1)          # north
    box(x0, y0 + t, x0 + t, y1 - t)  # west
    box(x1 - t, y0 + t, x1, y1 - t)  # east

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def build_stairs(steps, ox, oy, z_base, z_clip=None, name="stairs"):
    """Solid stepped flight from the recovered CAD treads.

    Each step is a box spanning the tread line and one going deep, running from the
    previous step's top to its own — so the profile is a real staircase rather than
    floating slabs. Stage 11 dropped the stair class entirely, so before this the
    plates showed only the walls around the stairwell.
    """
    verts, faces = [], []

    def box(cx, cy, ux, uy, width, depth, z0, z1):
        tx, ty = -uy, ux
        hw, hd = width / 2, depth / 2
        corners = [(cx - tx * hw - ux * hd, cy - ty * hw - uy * hd),
                   (cx + tx * hw - ux * hd, cy + ty * hw - uy * hd),
                   (cx + tx * hw + ux * hd, cy + ty * hw + uy * hd),
                   (cx - tx * hw + ux * hd, cy - ty * hw + uy * hd)]
        i = len(verts)
        for (px, py) in corners:
            verts.append((px, py, z0))
        for (px, py) in corners:
            verts.append((px, py, z1))
        faces.extend([(i, i+1, i+2), (i, i+2, i+3),
                      (i+4, i+6, i+5), (i+4, i+7, i+6),
                      (i, i+4, i+5), (i, i+5, i+1),
                      (i+1, i+5, i+6), (i+1, i+6, i+2),
                      (i+2, i+6, i+7), (i+2, i+7, i+3),
                      (i+3, i+7, i+4), (i+3, i+4, i)])

    prev_top = 0.0
    used = 0
    for st in steps:
        # a full 3.15 m flight would poke through the cutaway ceiling; stop at the
        # same plane everything else is cut at, so the flight rises and disappears
        if z_clip is not None and z_base + st["z"] > z_clip:
            break
        used += 1
        ax, ay = st["a"]; bx, by = st["b"]
        cx, cy = (ax + bx) / 2, (ay + by) / 2
        w = math.hypot(bx - ax, by - ay) or 1.0
        tx, ty = (bx - ax) / w, (by - ay) / w      # tread direction
        ux, uy = -ty, tx                           # run direction
        depth = max(0.22, st.get("going", 0.27))
        # The glTF importer maps glTF -Z (north) to Blender +Y, so a local +y in the
        # CAD frame becomes +y here — it is ADDED, not subtracted. Getting that sign
        # wrong put the whole flight in open floor instead of the stairwell.
        box(ox + cx, oy + cy, ux, uy, w, depth, z_base + prev_top, z_base + st["z"])
        prev_top = st["z"]

    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o, used


def build_from_faces(src, face_ids, name):
    """New object containing only the given faces of src."""
    me = src.data
    bm = bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table()
    keep = set(face_ids)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index not in keep], context="FACES")
    nm = bpy.data.meshes.new(name)
    bm.to_mesh(nm); bm.free()
    o = bpy.data.objects.new(name, nm)
    o.matrix_world = src.matrix_world.copy()
    bpy.context.scene.collection.objects.link(o)
    return o


def g2b(x, y, z):
    return (x, -z, y)


def main():
    A = argv()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene

    place = json.load(open(PLACE))
    items = [p for p in place["placements"]
             if p["unit"] == A.unit and p["floor"] == A.floor]
    if not items:
        raise SystemExit(f"no placements for {A.unit}/{A.floor}")
    idx = items[0]["floor_index"]
    vtype = items[0]["type"]                 # fabric type key, e.g. "B/D-shared"
    base_z = items[0]["y"] - idx * FH        # villa base in world Z
    ffl = base_z + idx * FH
    z_cut = ffl + CUT_ABOVE_FFL
    print(f"PLATE {A.unit}/{A.floor}  FFL={ffl:.2f}  cut={z_cut:.2f}")

    # ---- fabric -------------------------------------------------------------
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=FABRIC)
    fresh = [o for o in bpy.data.objects if o not in before]
    node = f"villa_{A.unit}"
    shell = None
    for o in fresh:
        if o.name == node or o.name.startswith(node + "."):
            shell = o
    if shell is None:
        raise SystemExit(f"{node} not found")
    for o in fresh:
        if o is not shell:
            bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    shell.select_set(True); bpy.context.view_layer.objects.active = shell
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    boxes, consecutive = split_boxes(shell)
    print(f"FABRIC {len(boxes)} boxes (consecutive-8 layout: {consecutive})")

    # this storey only
    on_floor = [b for b in boxes if ffl - 0.30 <= b[1] < z_cut]

    # footprint from the floor plates, to tell envelope walls from partitions
    plate = [b for b in on_floor if nearest_element(b[4], 0) in ("floor", "slab_edge")]
    if plate:
        px = [b[3][0] for b in plate]; py = [b[3][1] for b in plate]
        fx0, fx1, fy0, fy1 = min(px), max(px), min(py), max(py)
    else:
        allx = [b[3][0] for b in on_floor]; ally = [b[3][1] for b in on_floor]
        fx0, fx1, fy0, fy1 = min(allx), max(allx), min(ally), max(ally)
    # Only walls sitting ON the boundary stay full height. B-1 is 8.1 m wide, so a
    # 1.2 m band swallowed most partitions and left them blocking the view. The
    # generated envelope is now the exterior, so CAD walls are almost all partitions.
    # 0.0 => every CAD wall is a partition. The generated envelope is now the only
    # full-height wall, so keeping CAD perimeter walls tall as well both double-walls
    # the exterior and puts blinkers back in the plan.
    EDGE = 0.0

    groups = defaultdict(list)
    ceiling_faces = []
    for faces, zmin, zmax, cxy, rgb in boxes:
        el = nearest_element(rgb, zmax - zmin)
        if zmin >= z_cut:
            # slab directly above becomes the camera-invisible ceiling
            if zmin < z_cut + FH * 0.55 and el in ("floor", "slab_edge"):
                ceiling_faces += faces
            continue
        if zmin < ffl - 0.30:
            continue                              # storey below
        if el == "wall":
            # Every CAD wall is a partition. Boxes outside the plate bbox (balcony
            # returns) gave a negative edge distance and slipped through any positive
            # threshold, so the test is dropped rather than tuned.
            el = "wall_int"
        groups[el] += faces

    built = {}
    for el, faces in groups.items():
        o = build_from_faces(shell, faces, f"{el}")
        o.data.materials.clear(); o.data.materials.append(mat(el))
        built[el] = o
        note = ""
        if el == "wall_int" and A.low_wall > 0:
            cut_walls_low(o, ffl + A.low_wall)
            note = f"-> cut to {A.low_wall:.2f} m"
        print(f"   {el:10} {len(faces)//12:4} boxes {note}")

    # staircase, recovered from the CAD stair layer
    if os.path.exists(STAIRS):
        sd = json.load(open(STAIRS))
        fl = sd["types"].get(vtype, {}).get(A.floor)
        if fl and fl.get("steps"):
            # stairs.json is in the same per-floor local frame as the fabric; the plate
            # centres the plan on (-ex/2, +ey/2), so apply that same shift
            # placement.json world = villa origin + (local - ex/2, ey/2 - local_y);
            # recover the villa origin from any placed item to avoid re-deriving it
            # The floor plate spans the whole floor extent, so its bbox minimum IS the
            # local origin that stairs.json and the fabric share.
            ref = built.get("floor") or built.get("slab_edge")
            pts0 = [ref.matrix_world @ Vector(c) for c in ref.bound_box] if ref else [
                o.matrix_world @ Vector(c)
                for o in bpy.context.scene.collection.objects
                if o.type == "MESH" for c in o.bound_box]
            so = min(p.x for p in pts0)
            sy = min(p.y for p in pts0)
            stair, n = build_stairs(fl["steps"], so, sy, ffl, z_clip=z_cut)
            stair.data.materials.append(mat("stair"))
            print(f"   stairs     {n} treads, {fl['rise_m']*1000:.0f} mm rise, "
                  f"{fl['flights']} flights")

    # perimeter envelope, from the floor plate's true extent
    plate_obj = built.get("floor") or built.get("slab_edge")
    if plate_obj is not None:
        pts = [plate_obj.matrix_world @ Vector(c) for c in plate_obj.bound_box]
        ex0, ex1 = min(p.x for p in pts), max(p.x for p in pts)
        ey0, ey1 = min(p.y for p in pts), max(p.y for p in pts)
        env = build_envelope(ex0, ey0, ex1, ey1, ffl, WALL_H)
        env.data.materials.append(mat("wall_ext"))
        print(f"   envelope   {ex1-ex0:.1f} x {ey1-ey0:.1f} m perimeter, "
              f"{WALL_H:.2f} m tall (generated — absent from CAD)")
    if ceiling_faces:
        c = build_from_faces(shell, ceiling_faces, "ceiling_occluder")
        c.data.materials.clear(); c.data.materials.append(mat("ceiling"))
        c.visible_camera = False           # seen by every ray except the camera
        print(f"   ceiling    {len(ceiling_faces)//12:4} boxes (camera-invisible)")
    bpy.data.objects.remove(shell, do_unlink=True)

    # ---- furniture ----------------------------------------------------------
    cache, n = {}, 0
    for p in items:
        m = p["model"]
        if m not in cache:
            b4 = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=os.path.join(PLAIN, f"{m}.glb"))
            src = [o for o in bpy.data.objects if o not in b4 and o.type == "MESH"]
            for o in src:
                o.hide_render = o.hide_viewport = True
            cache[m] = src
        for proto in cache[m]:
            d = proto.copy(); d.data = proto.data
            d.hide_render = d.hide_viewport = False
            sc.collection.objects.link(d)
            d.matrix_world = (Matrix.Translation(Vector(g2b(p["x"], p["y"], p["z"])))
                              @ Matrix.Rotation(p["rot_y"], 4, "Z") @ proto.matrix_world)
        n += 1
    print(f"FURNITURE {n} pieces, {len(cache)} models")

    # ---- world + sun (measured against the approved renders) ----------------
    w = bpy.data.worlds.new("W"); sc.world = w; w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.639, 0.741, 0.855, 1.0)   # ~#D1DDE9, 8000 K
    bg.inputs[1].default_value = 0.95

    sd = bpy.data.lights.new("Sun", type="SUN")
    sd.energy = 1.60
    sd.angle = math.radians(4.0)        # soft penumbra, no crisp umbra
    sd.color = (1.0, 0.882, 0.757)      # ~5500 K
    sun = bpy.data.objects.new("Sun", sd); sc.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(26), 0.0, math.radians(75))

    # interior practicals: 2 W per m2 of floor, 2900 K, invisible to camera and glossy
    xs = [p["x"] for p in items]; zs = [p["z"] for p in items]
    fw = max(6.0, max(xs) - min(xs) + 4.0)
    fd = max(6.0, max(zs) - min(zs) + 4.0)
    ld = bpy.data.lights.new("Practicals", type="AREA")
    ld.shape = "RECTANGLE"; ld.size = fw; ld.size_y = fd
    ld.energy = 2.0 * fw * fd
    ld.color = (1.0, 0.706, 0.435)      # ~2900 K
    la = bpy.data.objects.new("Practicals", ld); sc.collection.objects.link(la)
    cx, cz = (min(xs) + max(xs)) / 2, (min(zs) + max(zs)) / 2
    la.location = Vector(g2b(cx, ffl + 2.80, cz))
    la.rotation_euler = (math.pi, 0, 0)
    la.visible_camera = False
    la.visible_glossy = False

    # ---- camera: 85 mm, pitch -42 deg, plan yaw +20 deg ---------------------
    objs = [o for o in sc.collection.objects if o.type == "MESH" and not o.hide_render]
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    tgt = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, ffl + 1.2))
    L, D = hi.x - lo.x, hi.y - lo.y
    phi = math.radians(20)
    W = L * math.cos(phi) + D * math.sin(phi)
    pit = math.radians(A.pitch)
    H = (L * math.sin(phi) + D * math.cos(phi)) * math.sin(pit) \
        + WALL_H * math.cos(pit)
    fit = max(W, H * 16 / 9) * 1.10
    rng = fit * 85.0 / 36.0

    cd = bpy.data.cameras.new("Cam"); cd.lens = 85.0; cd.sensor_width = 36.0
    cam = bpy.data.objects.new("Cam", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = tgt + Vector((rng * math.cos(pit) * math.sin(phi),
                                 -rng * math.cos(pit) * math.cos(phi),
                                 rng * math.sin(pit)))
    cam.rotation_euler = (math.radians(90.0 - A.pitch), 0.0, phi)
    print(f"CAMERA fit={fit:.1f} m  range={rng:.1f} m  h={cam.location.z:.1f} m")

    # ---- render -------------------------------------------------------------
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.refresh_devices()
    for d in pr.devices:
        d.use = (d.type == "METAL")
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.samples = A.samples
    sc.cycles.adaptive_min_samples = min(128, max(32, A.samples // 8))
    sc.cycles.adaptive_threshold = 0.005
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 12
    sc.cycles.diffuse_bounces = 6
    sc.cycles.glossy_bounces = 6
    sc.cycles.transmission_bounces = 12
    sc.cycles.sample_clamp_indirect = 10.0
    sc.cycles.blur_glossy = 1.0
    sc.render.resolution_x = 1672 * A.scale
    sc.render.resolution_y = 941 * A.scale
    sc.render.filter_size = 1.50
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = A.exposure
    sc.render.film_transparent = False
    sc.render.filepath = A.out
    sc.render.image_settings.file_format = "PNG"

    if A.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
    print("RENDERING...")
    bpy.ops.render.render(write_still=True)
    print(f"WROTE {A.out}")


main()
