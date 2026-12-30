"""Look test: the guide's lantern and its beam in the dark cave.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/beam_test.py" hand CAM_07_HeroSpot   carry it: the beam goes where we look
  py "D:/lovecraft/tools/unreal/look_tests/beam_test.py" look CAM_07_HeroSpot   it hangs in front of us, lit by the hero's lantern
  py "D:/lovecraft/tools/unreal/look_tests/beam_test.py" off                    back to the sky

Darkness, exposure and clean-up are the same as in lantern_test.py, and each of
the two tests removes the other's lantern. Tune the beam in beam_lantern.py.
"""
import importlib
import math
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the files beside this one
import beam_lantern  # noqa: E402
import lantern_test  # noqa: E402
import scene_exposure  # noqa: E402

DEFAULT_CAMERA = "CAM_07_HeroSpot"
AHEAD, LEFT, UP = 210.0, 45.0, 10.0            # "look": where the strap hangs, cm from the camera; 1.8 m from the hero's lamp
TURN = 215.0                                   # "look": 180 = the beam shines straight at us


def in_front(camera):
    """Where the lantern hangs in the "look" test, and which way it faces."""
    yaw = camera.get_actor_rotation().yaw
    a, eye = math.radians(yaw), camera.get_actor_location()
    spot = unreal.Vector(eye.x + AHEAD * math.cos(a) + LEFT * math.sin(a),
                         eye.y + AHEAD * math.sin(a) - LEFT * math.cos(a), eye.z + UP)
    return spot, yaw + TURN


def turn_on(mode, camera_name):
    camera = lantern_test.find_camera(camera_name)
    if camera is None:
        return
    lantern_test.remove_test_actors()
    lantern_test.set_sky(False)
    model = importlib.reload(beam_lantern)
    made = model.hold(camera) if mode == "hand" else [*model.place(*in_front(camera)), *lantern_test.add_lantern(camera)]
    for actor in (*importlib.reload(scene_exposure).add(), *made):
        actor.set_folder_path(lantern_test.FOLDER)
        actor.tags = [unreal.Name(lantern_test.TAG)]
    unreal.log(f"[beam_test] {mode}, {camera_name}: pilot that camera to look around")


def main():
    args = sys.argv[1:]
    if args[:1] in (["hand"], ["look"]):
        turn_on(args[0], args[1] if len(args) > 1 else DEFAULT_CAMERA)
    elif args[:1] == ["off"]:
        lantern_test.turn_off()
    else:
        unreal.log_error("[beam_test] usage: py beam_test.py hand | look [camera] | off")


if __name__ == "__main__":
    main()