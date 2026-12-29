"""Place the Blender cameras from manifest.json in the open Unreal level as CineCameraActors.

Usually run through tools/pipeline/manage.py (the cameras command, and the end of sync).
Directly, from the Output Log with the Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/importers/place_cameras.py" "D:/lovecraft/tbitc/export/blockout"

Each camera gets the Blender position, aim, focal length and sensor width, with
focus turned off (no depth-of-field blur yet). Re-running replaces the cameras
of the same names. Run it after import_assets.py: it compares the imported
meshes with the manifest to find which way Unreal flipped Blender's Y axis.
"""
import json
import math
import sys
from pathlib import Path

import unreal

ACTOR_TAG = "blender_import"
ASPECT = 16 / 9                      # filmback height = width / ASPECT
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(msg):
    unreal.log(f"[place_cameras] {msg}")


def warn(msg):
    unreal.log_warning(f"[place_cameras] {msg}")


def y_sign(manifest, group):
    """+1 or -1: how Blender Y maps to Unreal Y, read from the imported meshes."""
    placed = {a.get_actor_label(): a for a in actors.get_all_level_actors()
              if a.actor_has_tag(f"{ACTOR_TAG}:{group}")}
    entries = [e for e in manifest["meshes"] if e["name"] in placed]
    if not entries:
        warn("no imported meshes found; assuming Unreal Y = -Blender Y")
        return -1.0
    entry = max(entries, key=lambda e: abs(e["min_m"][1] + e["max_m"][1]))
    blender_y = (entry["min_m"][1] + entry["max_m"][1]) * 50.0          # centre, in cm
    origin, _ = placed[entry["name"]].get_actor_bounds(False)
    return 1.0 if origin.y * blender_y > 0 else -1.0


def blender_axes(rotation_deg):
    """Forward and up vectors of a Blender camera (it looks down local -Z, up is +Y)."""
    a, b, c = (math.radians(v) for v in rotation_deg)               # Euler XYZ
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    rot = [                                                         # Rz @ Ry @ Rx
        [cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa],
        [sc * cb, sc * sb * sa + cc * ca, sc * sb * ca - cc * sa],
        [-sb, cb * sa, cb * ca],
    ]
    forward = [-rot[i][2] for i in range(3)]
    up = [rot[i][1] for i in range(3)]
    return forward, up


def to_unreal(vec, sign, scale=1.0):
    return unreal.Vector(vec[0] * scale, vec[1] * sign * scale, vec[2] * scale)


def setup_lens(camera, entry):
    comp = camera.get_cine_camera_component()
    filmback = comp.get_editor_property("filmback")
    filmback.set_editor_property("sensor_width", entry["sensor_mm"])
    filmback.set_editor_property("sensor_height", entry["sensor_mm"] / ASPECT)
    comp.set_editor_property("filmback", filmback)
    comp.set_editor_property("current_focal_length", entry["lens_mm"])
    focus = comp.get_editor_property("focus_settings")
    focus.set_editor_property("focus_method", unreal.CameraFocusMethod.DISABLE)
    comp.set_editor_property("focus_settings", focus)


def run(folder):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    group = folder.name
    cams = manifest.get("cameras", [])
    if not cams:
        log("no cameras in this scene")
        return True
    names = {c["name"] for c in cams}
    for old in [a for a in actors.get_all_level_actors()
                if a.actor_has_tag(f"{ACTOR_TAG}:{group}:cameras") and a.get_actor_label() in names]:
        actors.destroy_actor(old)
    sign = y_sign(manifest, group)
    for entry in cams:
        forward, up = blender_axes(entry["rotation_deg"])
        rot = unreal.MathLibrary.make_rot_from_xz(to_unreal(forward, sign), to_unreal(up, sign))
        loc = to_unreal(entry["location_m"], sign, 100.0)
        camera = actors.spawn_actor_from_class(unreal.CineCameraActor, loc, rot)
        camera.set_actor_label(entry["name"])
        camera.set_folder_path(f"{group}/Cameras")
        camera.tags = [unreal.Name(ACTOR_TAG), unreal.Name(f"{ACTOR_TAG}:{group}:cameras")]
        setup_lens(camera, entry)
    log(f"placed {len(cams)} cameras (Unreal Y = {'+' if sign > 0 else '-'}Blender Y)")
    return True


def main():
    if len(sys.argv) < 2:
        unreal.log_error('[place_cameras] usage: py place_cameras.py "<export folder>"')
        return
    run(sys.argv[1])


if __name__ == "__main__":
    main()