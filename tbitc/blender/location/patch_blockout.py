"""Blockout for The Beast in the Cave: path, passage, arena.

The entry point: sets up the scene, calls one builder per place, adds the
cameras and saves. It holds no shapes itself: the path hall is in path_hall.py,
the dark passage in passage.py and the arena in arena.py.

Run headless from D:\\lovecraft\\tbitc\\blender\\location:
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background --factory-startup --python patch_blockout.py

Needs in the same folder: blockout_parts.py (plain geometry helpers),
rock_shapes.py (natural rock helpers), texture_blend.py (soft texture seams), and the three places: path_hall.py, passage.py, arena.py.
Writes blockout.blend next to this script.
Units: metres, Z up. World origin = the floor point where the dark passage
leaves the path (in the middle of the path's south wall). Everything is built
around that one origin, so all pieces land in place in Unreal.
"""
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))  # so Blender finds the files beside this one
import arena  # noqa: E402
import passage  # noqa: E402
import path_hall  # noqa: E402
import texture_blend  # noqa: E402
from blockout_parts import box, collection, add_camera  # noqa: E402

OUT = Path(__file__).with_name("blockout.blend")

TRAIL_Y = 12.0                         # where the scale person on the path stands
# Every place keeps its own sizes in its own file: path_hall.py, passage.py, arena.py.

# Viewport colours only. Real materials live in Unreal (strict separation).
SLOTS = {
    "M_Blockout_Rock": (0.50, 0.45, 0.35, 1.0),         # path hall, warm
    "M_Blockout_RockPassage": (0.46, 0.43, 0.39, 1.0),  # fades from warm to grey
    "M_Blockout_RockArena": (0.42, 0.42, 0.43, 1.0),    # grey
    "M_Blockout_Floor": (0.55, 0.50, 0.42, 1.0),
    "M_Blockout_Trail": (0.70, 0.62, 0.48, 1.0),
    "M_Blockout_Ref": (0.85, 0.15, 0.10, 1.0),
    "M_Blockout_Water": (0.10, 0.28, 0.30, 1.0),
}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    bpy.context.preferences.filepaths.save_version = 0  # no .blend1 backups


def make_slots():
    mats = {}
    for name, colour in SLOTS.items():
        mat = bpy.data.materials.new(name)
        mat.diffuse_color = colour
        mats[name] = mat
    return mats


def scale_ref(name, col, mats, x, y, z):
    """A red 1.8 m box: a person, for judging scale."""
    box(name, col, mats["M_Blockout_Ref"], x - 0.25, x + 0.25, y - 0.15, y + 0.15, z, z + 1.8)


def main():
    reset_scene()
    mats = make_slots()
    path_hall.build(collection("Path"), mats)
    passage.build(collection("Passage"), mats)
    arena.build(collection("Arena"), mats)
    cams = collection("Cameras")
    refs = collection("ScaleRefs")

    scale_ref("REF_Human_Path", refs, mats, 6.0, TRAIL_Y, 0.0)
    scale_ref("REF_Human_Hero", refs, mats, *arena.HERO, arena.FLOOR)
    scale_ref("REF_Creature", refs, mats, *arena.CREATURE, arena.FLOOR)

    # Scene 2: by the passage mouth, looking west along the trail.
    bpy.context.scene.camera = add_camera("CAM_02_Path", cams, (2.0, 4.0, 1.7), (90.0, 0.0, 90.0))
    add_camera("CAM_03_Chasm", cams, (-5.0, 14.8, 1.7), (55.0, 0.0, 10.0))
    for name, (location, rotation) in {**passage.CAMERAS, **arena.CAMERAS}.items():
        add_camera(name, cams, location, rotation, lens=18.0)

    texture_blend.store_all(bpy.data.objects, ("M_Blockout_RockPassage", "M_Blockout_RockArena"))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT))
    print(f"Saved {OUT}")


main()