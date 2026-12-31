"""Stands a person of the game in the level, in one of their poses. Used by hero_test.py and guide_test.py."""
import math

import unreal

FACES = 90.0                                   # the models themselves look along +Y
LEFT_HAND = "grip_l"
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def ground_below(point):
    """Height of the floor under a point, found with a ray straight down."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    hit = unreal.SystemLibrary.line_trace_single(
        world, point, unreal.Vector(point.x, point.y, point.z - 600.0), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1,
        True, [], unreal.DrawDebugTrace.NONE)
    if hit is None:
        unreal.log_warning("[stand_person] no floor found under him: move him by hand")
        return point.z - 170.0
    return point.z - hit.to_tuple()[3]                     # 3 = distance along the ray


def ahead_of(camera, distance):
    """The floor this many cm ahead of a camera."""
    yaw, eye = math.radians(camera.get_actor_rotation().yaw), camera.get_actor_location()
    place = unreal.Vector(eye.x + distance * math.cos(yaw), eye.y + distance * math.sin(yaw), eye.z)
    place.z = ground_below(place)
    return place


def stand(folder, mesh_name, pose_name, place, looks):
    """One mesh of a person. looks: the direction they look, degrees. None if something isn't imported."""
    mesh, pose = unreal.load_asset(f"{folder}/{mesh_name}"), unreal.load_asset(f"{folder}/{pose_name}")
    if mesh is None or pose is None:
        unreal.log_error(f"[stand_person] {folder}: {mesh_name if mesh is None else pose_name} not found")
        return None
    actor = actors.spawn_actor_from_class(
        unreal.SkeletalMeshActor, place, unreal.Rotator(roll=0.0, pitch=0.0, yaw=looks - FACES))
    actor.set_actor_label(mesh_name)
    body = actor.skeletal_mesh_component
    body.set_editor_property("animation_data", unreal.SingleAnimationPlayData(
        anim_to_play=pose, saved_looping=True, saved_playing=True, saved_position=0.0, saved_play_rate=1.0))
    body.set_animation_mode(unreal.AnimationMode.ANIMATION_SINGLE_NODE)
    body.set_skeletal_mesh_asset(mesh)                                         # last: the pose is taken now
    body.set_editor_property("bounds_scale", 3.0)
    body.set_update_animation_in_editor(True)
    fist = body.get_socket_transform(LEFT_HAND, unreal.RelativeTransformSpace.RTS_COMPONENT).translation
    unreal.log(f"[stand_person] {mesh_name}: left fist {abs(fist.x):.0f} cm from the middle, {fist.z:.0f} cm up")
    return actor


def looks(person):
    """The direction a standing person looks, degrees."""
    return person.get_actor_rotation().yaw + FACES