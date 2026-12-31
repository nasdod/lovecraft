"""Look test: props hang side by side in the dark cave, lit by the hero's lantern.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/prop_test.py" GuideRevolver GuideCan
  py "D:/lovecraft/tools/unreal/look_tests/prop_test.py" GuideCan CAM_02_Path    another camera
  py "D:/lovecraft/tools/unreal/look_tests/prop_test.py" off                     back to the sky

For props made of one mesh: GuideCan is /Game/Props/GuideCan/SM_GuideCan. They
keep more than a metre from the lamp, because closer things burn out to white.
"""
import importlib
import math
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the files beside this one
import lantern_test  # noqa: E402
import scene_exposure  # noqa: E402

DEFAULT_CAMERA = "CAM_07_HeroSpot"
AHEAD, UP, GAP = 170.0, -10.0, 35.0            # cm from the camera, and between two props
TURN = 90.0                                    # the props' front looks to our right
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def place(name, camera, aside):
    path = f"/Game/Props/{name}/SM_{name}"
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.log_error(f"[prop_test] {path} not found: run manage.py sync for it first")
        return []
    eye, yaw = camera.get_actor_location(), camera.get_actor_rotation().yaw
    a = math.radians(yaw)
    spot = unreal.Vector(eye.x + AHEAD * math.cos(a) - aside * math.sin(a),
                         eye.y + AHEAD * math.sin(a) + aside * math.cos(a), eye.z + UP)
    actor = actors.spawn_actor_from_object(unreal.load_asset(path), spot)
    actor.set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw + TURN), False)
    actor.set_actor_label(f"SM_{name}")
    return [actor]


def show(names, camera_name):
    camera = lantern_test.find_camera(camera_name)
    if camera is None:
        return
    lantern_test.remove_test_actors()
    lantern_test.set_sky(False)
    made = [*importlib.reload(scene_exposure).add(), *lantern_test.add_lantern(camera)]
    for i, name in enumerate(names):
        made += place(name, camera, (i - (len(names) - 1) / 2) * GAP)
    for actor in made:
        actor.set_folder_path(lantern_test.FOLDER)
        actor.tags = [unreal.Name(lantern_test.TAG)]
    unreal.log(f"[prop_test] {', '.join(names)} at {camera_name}")


def main():
    args = sys.argv[1:]
    cameras = [a for a in args if a.startswith("CAM_")]
    names = [a for a in args if not a.startswith("CAM_")]
    if names == ["off"]:
        lantern_test.turn_off()
    elif names:
        show(names, cameras[0] if cameras else DEFAULT_CAMERA)
    else:
        unreal.log_error("[prop_test] usage: py prop_test.py <prop> [<prop> ...] [camera] | off")


if __name__ == "__main__":
    main()