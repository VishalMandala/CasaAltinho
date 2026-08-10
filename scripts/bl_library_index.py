"""Measure every furniture model and write the library index.

  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/bl_library_index.py

WHY BLENDER AND NOT trimesh. The library is Draco-compressed and trimesh cannot decode
Draco — it returns a mesh with the right vertex COUNT but zero coordinates, so extents
come back [0, 0, 0] with no error raised. The placement script measured footprints that
way and silently got zeros for all 52 models, which made its fits() test compare every
block against a zero-sized object: everything fitted everything. Blender's glTF importer
decodes Draco natively, so it measures what actually ships.

Writes web/public/data/library-index.json — name -> width, depth, height in metres,
plus the floor offset, so both the placer and the web app read one measured source.
"""
import glob, json, math, os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "web/public/models/furniture")
OUT = os.path.join(ROOT, "web/public/data/library-index.json")

index = {}
for path in sorted(glob.glob(os.path.join(LIB, "*.glb"))):
    name = os.path.basename(path)[:-4]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        print(f"  {name:28} IMPORT FAILED {str(e)[:40]}")
        continue
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not objs:
        print(f"  {name:28} no meshes")
        continue
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    # Blender is Z-up after import; the plan footprint is X by Y, height is Z
    w, d, h = hi.x - lo.x, hi.y - lo.y, hi.z - lo.z
    faces = sum(len(o.data.polygons) for o in objs)
    index[name] = {
        "footprint_m": [round(w, 3), round(d, 3)],
        "height_m": round(h, 3),
        "floor_offset_m": round(lo.z, 4),
        "faces": faces,
        "bytes": os.path.getsize(path),
    }
    flag = "" if abs(lo.z) < 0.01 else f"  floor offset {lo.z:+.2f} m"
    print(f"  {name:28} {w:5.2f} x {d:5.2f} x {h:5.2f} m  {faces:6} faces{flag}")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"source": "measured in Blender from the shipped Draco GLBs",
           "note": "trimesh cannot decode Draco and returns zero extents without "
                   "erroring, so measuring must happen here",
           "models": index}, open(OUT, "w"), indent=1)
zero = [k for k, v in index.items() if max(v["footprint_m"]) <= 0]
print(f"\n  {len(index)} models indexed, {len(zero)} with a zero footprint {zero or ''}")
print(f"  -> {OUT}")
