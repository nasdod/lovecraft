"""Look test: the hero stands on the path, seen from behind.

Run inside Unreal, Output Log, Cmd box set to "Cmd", then give him the lantern:
  py "D:/lovecraft/tools/unreal/look_tests/hero_test.py" on
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on SK_Hero_Body

  hero_test.py on CAM_02_Path Pose_Kneel    another camera or pose
  hero_test.py off                          take him away

He stands a few steps ahead of the camera, his back to us and turned a little,
so his left side shows. Poses: Pose_Carry, Pose_LanternUp, Pose_TwoStones,
Pose_Throw, Pose_Kneel. After a new pose run lantern_test.py again too.
"""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import stand_person  # noqa: E402

HERO = "/Game/Characters/Hero"
MESHES = ("SK_Hero_Body", "SK_Hero_Head", "SK_Hero_Hat")
TAG = "look_test_hero"
FOLDER = "LookTest"
DEFAULT_CAMERA = "CAM_02_Path"
DEFAULT_POSE = "Pose_Carry"
AHEAD = 350.0                                  # cm from the camera
TURN = -25.0                                   # degrees from straight away from us: minus = to his left
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def find(label):
    return next((a for a in actors.get_all_level_actors() if a.get_actor_label() == label), None)


def remove():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for actor in old:
        actors.destroy_actor(actor)
    return len(old)


def stand(place, looks, pose_name):
    """Put him on this spot. looks: the direction he looks, degrees. Returns his meshes, the body first; [] if one is missing."""
    made = []
    for mesh_name in MESHES:
        actor = stand_person.stand(HERO, mesh_name, pose_name, place, looks)
        if actor is None:
            return []
        actor.set_folder_path(FOLDER)
        actor.tags = [unreal.Name(TAG)]
        made.append(actor)
    return made


def turn_on(camera_name, pose_name):
    camera = find(camera_name)
    if camera is None:
        unreal.log_error(f"[hero_test] {camera_name} not found")
        return
    remove()
    if stand(stand_person.ahead_of(camera, AHEAD), camera.get_actor_rotation().yaw + TURN, pose_name):
        unreal.log(f"[hero_test] {pose_name} in front of {camera_name}")


def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        turn_on(args[1] if len(args) > 1 else DEFAULT_CAMERA, args[2] if len(args) > 2 else DEFAULT_POSE)
    elif args[:1] == ["off"]:
        unreal.log(f"[hero_test] removed {remove()} actors")
    else:
        unreal.log_error("[hero_test] usage: py hero_test.py on [camera] [pose] | off")


if __name__ == "__main__":
    main()