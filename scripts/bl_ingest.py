"""Ingest a purchased furniture model and normalise it for this project.

  /Applications/Blender.app/Contents/MacOS/Blender -b --python bl_ingest.py -- \
      --src "_vendor/cgtrader/oatmeal_sectional" --name sofa_3seat_lux \
      --category sofa --expect-w 2.6

Marketplace models are wildly inconsistent — centimetres or inches instead of metres,
origin at the world centre or floating above it, Z-up or Y-up, a hundred loose parts,
textures in a sibling folder with absolute paths from someone else's machine. Every one
of those breaks placement silently: the piece lands in the right spot at the wrong size
or half-buried in the slab, and nothing errors.

This normalises all of it: metres, +Y up on export, origin centred in plan with the
FLOOR AT ZERO (which is what placement.json assumes), textures packed into the .glb.

Scale is inferred from the object's own bounding box against a known real-world size for
the category, so a 260 cm sofa exported in centimetres is caught rather than placed as a
2.6 km sofa.
"""
import argparse, json, math, os, sys, glob

import bpy
from mathutils import Vector

# plausible real-world long-axis size per category, metres (min, typical, max)
EXPECT = {
    "sofa":        (1.60, 2.40, 3.60),
    "armchair":    (0.70, 0.95, 1.30),
    "chair":       (0.40, 0.55, 0.75),
    "bed":         (1.80, 2.10, 2.40),
    "table":       (0.80, 1.80, 3.20),
    "coffeetable": (0.60, 1.10, 1.60),
    "cabinet":     (0.60, 1.60, 3.00),
    "wardrobe":    (0.80, 1.80, 3.20),
    "nightstand":  (0.30, 0.50, 0.80),
    "lamp":        (0.15, 0.45, 1.90),
    "rug":         (1.20, 2.40, 4.00),
    "plant":       (0.30, 1.20, 2.60),
    "sanitary":    (0.30, 0.60, 1.40),
    "decor":       (0.05, 0.30, 1.00),
}

IMPORTERS = {
    ".glb": "gltf", ".gltf": "gltf", ".fbx": "fbx", ".obj": "obj",
    ".dae": "dae", ".stl": "stl", ".ply": "ply", ".usd": "usd",
    ".usda": "usd", ".usdc": "usd", ".usdz": "usd", ".blend": "blend",
}


def argv():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--src", required=True, help="file, or folder to search")
    p.add_argument("--name", required=True, help="output asset name")
    p.add_argument("--category", default="decor", choices=sorted(EXPECT))
    p.add_argument("--expect-w", type=float, default=0.0,
                   help="known long-axis size in m; overrides the category guess")
    p.add_argument("--out-dir",
                   default="/Users/vijeethrao/Documents/Vishal/Projects/Casa Altinho/"
                           "web/public/models/furniture")
    p.add_argument("--max-faces", type=int, default=40000)
    p.add_argument("--tex", type=int, default=1024)
    p.add_argument("--dry-run", action="store_true")
    return p.parse_args(a)


def find_model(src):
    if os.path.isfile(src):
        return src
    best, best_rank = None, 99
    order = [".glb", ".gltf", ".fbx", ".obj", ".dae", ".blend", ".usdz", ".stl"]
    for p in glob.glob(os.path.join(src, "**", "*"), recursive=True):
        e = os.path.splitext(p)[1].lower()
        if e in order and order.index(e) < best_rank:
            best, best_rank = p, order.index(e)
    return best


def do_import(path):
    e = os.path.splitext(path)[1].lower()
    kind = IMPORTERS.get(e)
    if kind == "gltf":
        bpy.ops.import_scene.gltf(filepath=path)
    elif kind == "fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif kind == "obj":
        bpy.ops.wm.obj_import(filepath=path)
    elif kind == "dae":
        bpy.ops.wm.collada_import(filepath=path)
    elif kind == "stl":
        bpy.ops.wm.stl_import(filepath=path)
    elif kind == "ply":
        bpy.ops.wm.ply_import(filepath=path)
    elif kind == "usd":
        bpy.ops.wm.usd_import(filepath=path)
    elif kind == "blend":
        with bpy.data.libraries.load(path) as (src, dst):
            dst.objects = src.objects
        for o in dst.objects:
            if o is not None:
                bpy.context.scene.collection.objects.link(o)
    else:
        raise SystemExit(f"unsupported format: {e}")


def main():
    A = argv()
    bpy.ops.wm.read_factory_settings(use_empty=True)

    path = find_model(A.src)
    if not path:
        raise SystemExit(f"no importable model under {A.src}")
    print(f"SOURCE {path}")
    do_import(path)

    meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
    if not meshes:
        raise SystemExit("no meshes imported")
    print(f"IMPORTED {len(meshes)} mesh objects, "
          f"{sum(len(o.data.polygons) for o in meshes)} faces")

    # join everything into one object
    bpy.ops.object.select_all(action="DESELECT")
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    def bounds():
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
        hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        return lo, hi

    lo, hi = bounds()
    dim = hi - lo
    print(f"RAW dims {dim.x:.3f} x {dim.y:.3f} x {dim.z:.3f} (Blender units)")

    # ---- scale ---------------------------------------------------------------
    target = A.expect_w if A.expect_w > 0 else EXPECT[A.category][1]
    lo_ok, _, hi_ok = EXPECT[A.category]
    longest = max(dim.x, dim.y)
    if longest <= 1e-6:
        raise SystemExit("degenerate bounds")
    if lo_ok <= longest <= hi_ok and A.expect_w <= 0:
        factor = 1.0
        print(f"SCALE already plausible for '{A.category}' ({longest:.2f} m) — unchanged")
    else:
        factor = target / longest
        # snap to a common unit mistake when close, rather than an arbitrary fudge
        for nice, label in ((0.01, "cm->m"), (0.001, "mm->m"), (0.0254, "in->m"),
                            (0.3048, "ft->m"), (1.0, "none")):
            if abs(factor - nice) / nice < 0.12:
                factor, why = nice, label
                break
        else:
            why = f"fit to {target:.2f} m"
        print(f"SCALE x{factor:.5f} ({why}): {longest:.3f} -> {longest*factor:.3f} m")
        obj.scale = (factor, factor, factor)
        bpy.ops.object.transform_apply(scale=True)
        lo, hi = bounds()
        dim = hi - lo

    # ---- origin: centred in plan, FLOOR AT ZERO ------------------------------
    off = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z))
    obj.data.transform(Vector((0, 0, 0)).to_track_quat().to_matrix().to_4x4())
    for v in obj.data.vertices:
        v.co -= off
    obj.data.update()
    obj.location = (0, 0, 0)
    lo, hi = bounds()
    print(f"ORIGIN floor at 0; final {hi.x-lo.x:.3f} x {hi.y-lo.y:.3f} x {hi.z-lo.z:.3f} m")

    # ---- decimate if heavy ---------------------------------------------------
    nf = len(obj.data.polygons)
    if nf > A.max_faces:
        m = obj.modifiers.new("dec", "DECIMATE")
        m.ratio = A.max_faces / nf
        bpy.ops.object.modifier_apply(modifier=m.name)
        print(f"DECIMATE {nf} -> {len(obj.data.polygons)} faces")

    # ---- textures ------------------------------------------------------------
    for im in bpy.data.images:
        if im.source == "FILE" and max(im.size) > A.tex:
            im.scale(min(A.tex, im.size[0]), min(A.tex, im.size[1]))
    bpy.ops.file.pack_all()

    if A.dry_run:
        print("DRY RUN — nothing written")
        return

    os.makedirs(A.out_dir, exist_ok=True)
    dst = os.path.join(A.out_dir, f"{A.name}.glb")
    bpy.ops.export_scene.gltf(
        filepath=dst, export_format="GLB", use_selection=False,
        export_yup=True, export_apply=True, export_materials="EXPORT",
        export_image_format="AUTO")
    kb = os.path.getsize(dst) / 1024
    print(f"WROTE {dst} ({kb:.0f} KB)")
    print(json.dumps({"name": A.name, "category": A.category,
                      "size_m": [round(hi.x-lo.x, 3), round(hi.z-lo.z, 3),
                                 round(hi.y-lo.y, 3)],
                      "faces": len(obj.data.polygons), "bytes": os.path.getsize(dst),
                      "source": os.path.basename(path)}))


main()
