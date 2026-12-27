"""Build a low-poly rock SM_Rock_01 and save it to rock.blend (as an asset).

The material M_Stone is linked (not copied) from ../materials/stone.blend,
so run materials/stone.py first.

Run headless:
    blender.exe --background --factory-startup --python rock.py

Change SEED (and NAME) for another rock variant.
"""
import os
import random

import bpy
from mathutils import Matrix, Vector

SEED = 1
NAME = "SM_Rock_01"
SUBDIVISIONS = 3          # ico sphere: 2 -> 80 faces, 3 -> 320 faces
SQUASH = (1.0, 0.8, 0.55)  # base proportions (x, y, z)
JITTER = 0.08             # random per-vertex offset, metres
DISPLACE_STRENGTH = 0.25
DISPLACE_SIZE = 0.6       # noise texture scale
SMOOTH_FACTOR = 0.9       # softens spikes left by jitter + displace
SMOOTH_REPEAT = 1
SHADE_SMOOTH = True       # smooth shading, matches the hand-tweaked look

MAT_NAME = "M_Stone"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(HERE, "rock.blend")
STONE_LIB = os.path.normpath(os.path.join(HERE, "..", "materials", "stone.blend"))


def clear_scene():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for coll in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras, bpy.data.lights):
        for block in list(coll):
            coll.remove(block)


def link_material():
    if not os.path.exists(STONE_LIB):
        raise FileNotFoundError(f"{STONE_LIB} missing: run materials/stone.py first")
    with bpy.data.libraries.load(STONE_LIB, link=True, relative=True) as (src, dst):
        if MAT_NAME not in src.materials:
            raise RuntimeError(f"{MAT_NAME} not found in {STONE_LIB}")
        dst.materials = [MAT_NAME]
    return dst.materials[0]


def build_rock(rng):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=SUBDIVISIONS, radius=0.5)
    obj = bpy.context.active_object
    obj.name = NAME
    mesh = obj.data
    mesh.name = NAME

    # Squash with a little random variation per axis, then jitter vertices.
    sx, sy, sz = (s * rng.uniform(0.85, 1.15) for s in SQUASH)
    mesh.transform(Matrix.Diagonal((sx, sy, sz, 1.0)))
    for v in mesh.vertices:
        v.co += Vector((rng.uniform(-1, 1) for _ in range(3))) * JITTER

    # Displace with a noise texture. Shift the mesh by a seeded offset first so
    # each SEED samples a different part of the noise, then shift it back.
    offset = Vector((rng.uniform(-100, 100) for _ in range(3)))
    mesh.transform(Matrix.Translation(offset))
    tex = bpy.data.textures.new(f"{NAME}_noise", type="CLOUDS")
    tex.noise_scale = DISPLACE_SIZE
    tex.noise_depth = 1
    mod = obj.modifiers.new("Displace", "DISPLACE")
    mod.texture = tex
    mod.texture_coords = "LOCAL"
    mod.strength = DISPLACE_STRENGTH
    mod.mid_level = 0.5
    smooth = obj.modifiers.new("Smooth", "SMOOTH")
    smooth.factor = SMOOTH_FACTOR
    smooth.iterations = SMOOTH_REPEAT
    smooth.use_x = smooth.use_y = smooth.use_z = True

    # Apply the modifiers without operator context: bake the evaluated mesh.
    depsgraph = bpy.context.evaluated_depsgraph_get()
    smooth.show_viewport = False
    depsgraph.update()
    rough = [v.co.copy() for v in obj.evaluated_get(depsgraph).data.vertices]
    smooth.show_viewport = True
    depsgraph.update()
    baked = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph))
    moved = max((a.co - b).length for a, b in zip(baked.vertices, rough))
    print(f"[rock] smooth moved vertices by up to {moved:.3f} m")
    obj.modifiers.clear()
    old = obj.data
    obj.data = baked
    bpy.data.meshes.remove(old)
    bpy.data.textures.remove(tex)
    mesh = obj.data
    mesh.name = NAME
    mesh.transform(Matrix.Translation(-offset))

    # Origin at the base centre, sitting on Z=0.
    xs = [v.co.x for v in mesh.vertices]
    ys = [v.co.y for v in mesh.vertices]
    min_z = min(v.co.z for v in mesh.vertices)
    base = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, min_z))
    mesh.transform(Matrix.Translation(-base))
    obj.location = (0.0, 0.0, 0.0)

    for p in mesh.polygons:
        p.use_smooth = SHADE_SMOOTH
    return obj


def main():
    rng = random.Random(SEED)
    clear_scene()
    bpy.context.preferences.filepaths.save_version = 0  # no rock.blend1 backups
    # Save once first so the library path can be stored relative to rock.blend.
    bpy.ops.wm.save_as_mainfile(filepath=OUT_PATH)
    mat = link_material()
    obj = build_rock(rng)
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    obj.asset_mark()
    bpy.ops.wm.save_as_mainfile(filepath=OUT_PATH, relative_remap=True)
    print(f"[rock] saved {NAME} ({len(obj.data.polygons)} faces) -> {OUT_PATH}")


main()
