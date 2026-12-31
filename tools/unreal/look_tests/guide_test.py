"""Look test: the guide comes towards us with his lantern, in the dark cave.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/guide_test.py" on
  py "D:/lovecraft/tools/unreal/look_tests/guide_test.py" on CAM_02_Path Pose_Pistol    another camera or pose
  py "D:/lovecraft/tools/unreal/look_tests/guide_test.py" off                           back to the sky

The camera holds the hero's lantern, so he is lit the way the hero sees him. He
carries his own lantern, the can and the revolver on his belt. In Pose_Pistol the
revolver is in his hand, in Pose_Clutch it lies on the floor by his right foot.
Poses: Pose_Search, Pose_Pistol, Pose_Clutch.
"""
import importlib
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the files beside this one
import beam_lantern  # noqa: E402
import guide_things  # noqa: E402
import lantern_test  # noqa: E402
import scene_exposure  # noqa: E402
import stand_person  # noqa: E402

GUIDE = "/Game/Characters/Guide"
MESHES = ("SK_Guide_Body", "SK_Guide_Head", "SK_Guide_Cap")      # the body first: his things hang on it
REVOLVER_AT = {"Pose_Search": "holster", "Pose_Pistol": "gun"}
DEFAULT_CAMERA = "CAM_07_HeroSpot"
DEFAULT_POSE = "Pose_Search"
AHEAD = 280.0                                  # cm from the camera
TURN = 180.0 + 35.0                            # he comes towards us, but his beam passes beside the camera


def show(camera_name, pose):
    camera = lantern_test.find_camera(camera_name)
    if camera is None:
        return
    lantern_test.remove_test_actors()
    place, looks = stand_person.ahead_of(camera, AHEAD), camera.get_actor_rotation().yaw + TURN
    guide = [stand_person.stand(GUIDE, mesh, pose, place, looks) for mesh in MESHES]
    made = [actor for actor in guide if actor]
    if len(made) == len(MESHES):
        made += [*importlib.reload(beam_lantern).hold(guide[0]), *importlib.reload(guide_things).hang_can(guide[0])]
        if pose in REVOLVER_AT:
            made += guide_things.give_revolver(guide[0], REVOLVER_AT[pose])
        else:
            made += guide_things.drop_revolver(guide[0])
        lantern_test.set_sky(False)
        made += [*importlib.reload(scene_exposure).add(), *lantern_test.add_lantern(camera)]
        unreal.log(f"[guide_test] {pose} in front of {camera_name}")
    for actor in made:
        actor.set_folder_path(lantern_test.FOLDER)
        actor.tags = [unreal.Name(lantern_test.TAG)]

def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        show(args[1] if len(args) > 1 else DEFAULT_CAMERA, args[2] if len(args) > 2 else DEFAULT_POSE)
    elif args[:1] == ["off"]:
        lantern_test.turn_off()
    else:
        unreal.log_error("[guide_test] usage: py guide_test.py on [camera] [pose] | off")


if __name__ == "__main__":
    main()