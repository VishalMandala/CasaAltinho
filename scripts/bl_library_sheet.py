"""Render every furniture model on a neutral backdrop, as a contact sheet.

  /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/bl_library_sheet.py

Judging a model's colour by reading its glTF material graph is unreliable: a piece can
carry four materials, one near-black and three light, and any single averaged number
misleads. coffee_table_wood measured 0.61 by that method and renders as a black disc,
because one of its materials has baseColorFactor 0.0035.

So the library is judged the way it will actually be seen — rendered in Cycles, under
the same sun and sky as the plates, on the same neutral card, at a fixed camera
distance so relative sizes are honest too.
"""
import glob, json, math, os, sys

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "web/public/models/furniture")
OUT = os.path.join(ROOT, "_stage0/stage22")
os.makedirs(OUT, exist_ok=True)
SIZE, SAMPLES = 320, 96


def setup_world():
    w = bpy.data.worlds.new("W")
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.639, 0.741, 0.855, 1.0)
    bg.inputs[1].default_value = 0.95
    sd = bpy.data.lights.new("Sun", type="SUN")
    sd.energy, sd.angle = 1.6, math.radians(4.0)
    sd.color = (1.0, 0.882, 0.757)
    sun = bpy.data.objects.new("Sun", sd)
    bpy.context.scene.collection.objects.link(sun)
    sun.rotation_euler = (math.radians(26), 0.0, math.radians(75))
    # neutral card, same value as the plate floor so colours are comparable
    bpy.ops.mesh.primitive_plane_add(size=40, location=(0, 0, 0))
    card = bpy.context.active_object
    m = bpy.data.materials.new("card")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.78, 0.77, 0.75, 1)
    b.inputs["Roughness"].default_value = 0.9
    card.data.materials.append(m)


def render_one(path, dst):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    setup_world()
    before = set(bpy.data.objects)
    try:
        bpy.ops.import_scene.gltf(filepath=path)
    except Exception as e:
        print(f"  IMPORT FAIL {os.path.basename(path)}: {str(e)[:60]}")
        return False
    objs = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    if not objs:
        return False
    pts = [o.matrix_world @ Vector(c) for o in objs for c in o.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (lo + hi) / 2
    span = max(hi.x - lo.x, hi.y - lo.y, hi.z - lo.z, 0.3)

    cd = bpy.data.cameras.new("C"); cd.lens = 55
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam); sc.camera = cam
    d = span * 2.6
    cam.location = ctr + Vector((d * 0.62, -d * 0.72, d * 0.55))
    cam.rotation_euler = (ctr - cam.location).to_track_quat("-Z", "Y").to_euler()

    sc.render.engine = "CYCLES"; sc.cycles.device = "GPU"
    pr = bpy.context.preferences.addons["cycles"].preferences
    pr.compute_device_type = "METAL"; pr.refresh_devices()
    for dv in pr.devices:
        dv.use = (dv.type == "METAL")
    sc.cycles.samples = SAMPLES
    sc.cycles.use_denoising = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.exposure = 1.2
    sc.render.filepath = dst
    sc.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return True


tiles_dir = os.path.join(OUT, "tiles")
os.makedirs(tiles_dir, exist_ok=True)
done = []
for p in sorted(glob.glob(os.path.join(LIB, "*.glb"))):
    n = os.path.basename(p)[:-4]
    dst = os.path.join(tiles_dir, f"{n}.png")
    if render_one(p, dst):
        done.append(n)
        print(f"  rendered {n}")
json.dump(done, open(os.path.join(OUT, "rendered.json"), "w"), indent=1)
print(f"\n{len(done)} tiles -> {tiles_dir}")
