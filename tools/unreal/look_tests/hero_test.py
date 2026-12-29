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
import math
import sys

import unreal

HERO = "/Game/Characters/Hero"
MESHES = ("SK_Hero_Body", "SK_Hero_Head", "SK_Hero_Hat")
TAG = "look_test_hero"
FOLDER = "LookTest"
DEFAULT_CAMERA = "CAM_02_Path"
DEFAULT_POSE = "Pose_Carry"
AHEAD = 350.0                                  # cm from the camera
TURN = -25.0                                   # degrees from straight away from us: minus = to his left
FACES = 90.0                                   # the model itself looks along +Y
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def find(label):
    return next((a for a in actors.get_all_level_actors() if a.get_actor_label() == label), None)


def remove():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for actor in old:
        actors.destroy_actor(actor)
    return len(old)


def ground_below(point):
    """Height of the floor under a point, found with a ray straight down."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(
        world, point, unreal.Vector(point.x, point.y, point.z - 600.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True, [], unreal.DrawDebugTrace.NONE)
    if hit is None:
        unreal.log_warning("[hero_test] no floor found under him: move him by hand")
        return point.z - 170.0
    return point.z - hit.to_tuple()[3]                     # 3 = distance along the ray


def stand(mesh_name, pose, place, yaw):
    actor = actors.spawn_actor_from_class(
        unreal.SkeletalMeshActor, place, unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    actor.set_actor_label(mesh_name)
    actor.set_folder_path(FOLDER)
    actor.tags = [unreal.Name(TAG)]
    body = actor.skeletal_mesh_component
    body.set_editor_property("animation_data", unreal.SingleAnimationPlayData(
        anim_to_play=pose, saved_looping=True, saved_playing=True, saved_position=0.0, saved_play_rate=1.0))
    body.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    body.set_skeletal_mesh_asset(unreal.load_asset(f"{HERO}/{mesh_name}"))     # last: he takes his pose now
    body.set_update_animation_in_editor(True)
    fist = body.get_socket_transform("grip_l", unreal.RelativeTransformSpace.RTS_COMPONENT).translation
    unreal.log(f"[hero_test] {mesh_name}: left fist {abs(fist.x):.0f} cm from his middle, {fist.z:.0f} cm up")


def turn_on(camera_name, pose_name):
    camera, pose = find(camera_name), unreal.load_asset(f"{HERO}/{pose_name}")
    if camera is None or pose is None:
        unreal.log_error(f"[hero_test] {camera_name if camera is None else pose_name} not found")
        return
    remove()
    away = camera.get_actor_rotation().yaw
    eye = camera.get_actor_location()
    place = unreal.Vector(eye.x + AHEAD * math.cos(math.radians(away)),
                          eye.y + AHEAD * math.sin(math.radians(away)), eye.z)
    place.z = ground_below(place)
    for mesh_name in MESHES:
        stand(mesh_name, pose, place, away + TURN - FACES)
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