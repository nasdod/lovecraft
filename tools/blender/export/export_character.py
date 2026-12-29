"""Export a character to Unreal: its meshes with the skeleton, its poses, and manifest.json.

Usually run through tools\\pipeline\\manage.py: a scene in a "characters" folder comes here,
every other scene goes to export_fbx.py. Output folder: <story>\\export\\<blend name>\\
  SK_*.fbx     one per mesh, each with the whole skeleton
  Pose_*.fbx   one per Blender action, the skeleton only

It runs prepare.py's checks first and exports nothing if any fail.
Everything is scaled to centimetres before the export, in memory only: with
metres, Unreal can end up with a skeleton that is scaled 100 times.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import bpy
from bpy_extras.anim_utils import action_get_channelbag_for_slot
from mathutils import Matrix

sys.path.insert(0, str(Path(__file__).parent))  # so Blender finds the files beside this one
from export_fbx import MANIFEST_VERSION, default_out_dir, mesh_entry  # noqa: E402
from prepare import run_checks  # noqa: E402

CM = 100.0                                       # centimetres in one Blender metre


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="export_character.py")
    parser.add_argument("--out", help="output folder (default: <story>/export/<blend name>)")
    return parser.parse_args(argv)


def find_skeleton(objs):
    rigs = {obj.find_armature() for obj in objs}
    if len(rigs) != 1 or None in rigs:
        sys.exit("export_character: every mesh must hang on the same single skeleton")
    return rigs.pop()


def to_centimetres(rig, objs, poses):
    """Make the numbers 100 times larger and call the unit a centimetre. The real size stays."""
    grow = Matrix.Scale(CM, 4)
    rig.data.transform(grow)
    for obj in objs:
        obj.data.transform(grow)
    for pose in poses:
        for curve in action_get_channelbag_for_slot(pose, pose.slots[0]).fcurves:
            if curve.data_path.endswith("location"):
                for key in curve.keyframe_points:
                    key.co.y *= CM
                curve.update()
    bpy.context.scene.unit_settings.scale_length = 1.0 / CM


def write_fbx(path, objs, types, with_pose):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objs:
        obj.hide_set(False)
        obj.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        object_types=types,
        axis_forward="-Z",
        axis_up="Y",
        mesh_smooth_type="FACE",
        add_leaf_bones=False,                    # no extra bones at the finger tips
        use_armature_deform_only=False,          # keep eyes, grip_l and grip_r: they move no skin
        bake_anim=with_pose,
        bake_anim_use_all_actions=False,
        bake_anim_use_nla_strips=False,
        bake_anim_simplify_factor=0.0,
        path_mode="STRIP",
    )


def write_pose(path, rig, pose):
    """A still pose as an animation of two equal frames: Unreal skips one with no length."""
    scene = bpy.context.scene
    scene.frame_start, scene.frame_end = 1, 2
    rig.animation_data_create()
    rig.animation_data.action = pose
    rig.animation_data.action_slot = pose.slots[0]
    write_fbx(path, [rig], {"ARMATURE"}, with_pose=True)
    rig.animation_data.action = None


def main():
    args = parse_args()
    blend = Path(bpy.data.filepath)
    objs, errors, warnings = run_checks()
    for line in warnings:
        print(f"WARNING  {line}")
    for line in errors:
        print(f"ERROR    {line}")
    if errors:
        sys.exit(f"export_character: {len(errors)} error(s), nothing exported")

    out = Path(args.out) if args.out else default_out_dir(blend)
    out.mkdir(parents=True, exist_ok=True)
    rig = find_skeleton(objs)
    poses = sorted(bpy.data.actions, key=lambda action: action.name)
    meshes = [mesh_entry(obj, f"{obj.name}.fbx") for obj in objs]    # sizes in metres, so before scaling

    to_centimetres(rig, objs, poses)
    for obj in objs:
        write_fbx(out / f"{obj.name}.fbx", [rig, obj], {"ARMATURE", "MESH"}, with_pose=False)
    for pose in poses:
        write_pose(out / f"{pose.name}.fbx", rig, pose)

    manifest = {
        "version": MANIFEST_VERSION,
        "source": blend.name,
        "area": blend.parent.name,
        "exported_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "units": "m",
        "meshes": meshes,
        "poses": [{"name": pose.name, "file": f"{pose.name}.fbx"} for pose in poses],
        "cameras": [],
    }
    (out / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"=== export_character: {len(meshes)} meshes, {len(poses)} poses -> {out}")


if __name__ == "__main__":
    main()