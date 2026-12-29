"""The Blender file around a model: empty scene, material slots, collections, saving."""
import bmesh
import bpy
from mathutils import Matrix

from shapes.mesh import finish, new_bmesh


def reset_scene():
    """An empty scene in metres."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups


def make_slots(slots):
    """{slot name: viewport colour} -> {slot name: material}. Real materials live in Unreal."""
    mats = {}
    for name, colour in slots.items():
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = colour
        mats[name] = mat
    return mats


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def fist(name, col, mat):
    """A box the size of a closed hand around the origin, for judging scale."""
    bm = new_bmesh()
    bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Diagonal((0.09, 0.07, 0.07, 1.0)))
    obj = finish(bm, name, col, [mat])
    obj.display_type = "WIRE"
    return obj


def save(path, objects):
    """Save the .blend and print the size of every mesh."""
    bpy.ops.wm.save_as_mainfile(filepath=str(path))
    for obj in objects:
        obj.data.calc_loop_triangles()
        print(f"=== {obj.name}: {len(obj.data.loop_triangles)} triangles, {len(obj.data.materials)} materials")
    print(f"Saved {path}")