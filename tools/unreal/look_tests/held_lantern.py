"""The lantern model in the hero's hand, for the look tests. Used by lantern_test.py.

The handle hangs on a camera or in a person's left hand and always stays
upright; the other parts and the light hang on the handle.
"""
import math

import unreal

FOLDER = "/Game/Props/HeroLantern"
PREFIX = "SM_HeroLantern_"
HAND_OFFSET = unreal.Vector(40, 25, -7)        # cm from the camera: ahead, right, down
LEFT_HAND = "grip_l" 
FLAME_OFFSET = unreal.Vector(0, 0, -23)        # cm from the grip to the middle of the flame
SEE_THROUGH = ("Globe", "Flame")               # these must not throw shadows, the light is inside them
SHADOW = "/Game/Materials/Props/MI_Lantern_Shadow"        # the lantern's shadow, drawn in the light
LIGHT_TURN = unreal.Rotator(roll=0.0, pitch=90.0, yaw=0.0)  # turns the drawn shadow with the light
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def spawn(part, location):
    mesh = unreal.load_asset(f"{FOLDER}/{PREFIX}{part}")
    actor = actors.spawn_actor_from_object(mesh, location)
    actor.set_actor_label(PREFIX + part)
    body = actor.static_mesh_component
    body.set_mobility(unreal.ComponentMobility.MOVABLE)
    if part in SEE_THROUGH:
        body.set_editor_property("cast_shadow", False)
        body.set_editor_property("affect_dynamic_indirect_lighting", False)   # LT_Lantern gives the light
    if part == "Globe":
        body.set_editor_property("translucency_sort_priority", 1)             # glass is drawn over the flame
    return actor


def hang(actor, parent, offset, bone=""):
    rule = unreal.AttachmentRule.KEEP_WORLD
    actor.attach_to_actor(parent, bone, rule, rule, rule, False)
    actor.root_component.set_editor_property("relative_location", offset)

def fist_yaw(person):
    """Direction of the closed fist, so that the wooden grip lies along it."""
    along = unreal.MathLibrary.get_right_vector(person.skeletal_mesh_component.get_socket_rotation(LEFT_HAND))
    return math.degrees(math.atan2(along.y, along.x))


def hold(holder):
    """Hang the lantern on a camera or a person. Returns its parts, the handle first; [] if not imported."""
    parts = ("Handle", "Body", "Globe", "Flame")
    if not all(unreal.EditorAssetLibrary.does_asset_exist(f"{FOLDER}/{PREFIX}{p}") for p in parts):
        unreal.log_warning("[held_lantern] no lantern model yet: run manage.py sync hero_lantern")
        return []
    made = [spawn(part, holder.get_actor_location()) for part in parts]
    handle = made[0]
    for actor in made[1:]:
        hang(actor, handle, unreal.Vector(0, 0, 0))
    if isinstance(holder, unreal.SkeletalMeshActor):
        hang(handle, holder, unreal.Vector(0, 0, 0), LEFT_HAND)
        yaw = fist_yaw(holder)
    else:
        hang(handle, holder, HAND_OFFSET)
        yaw = holder.get_actor_rotation().yaw
    upright = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw)
    handle.root_component.set_absolute(False, True, False)
    handle.root_component.set_editor_property("relative_rotation", upright)
    return made


def draw_shadow(parts, light):
    """Use the drawn shadow instead of the real one. Rocks still cast real shadows."""
    if not unreal.EditorAssetLibrary.does_asset_exist(SHADOW):
        unreal.log_warning("[held_lantern] no MI_Lantern_Shadow yet: the lantern casts its hard real shadow")
        return
    light.point_light_component.set_light_function_material(unreal.load_asset(SHADOW))
    light.root_component.set_editor_property("relative_rotation", LIGHT_TURN)
    for part in parts:
        part.static_mesh_component.set_editor_property("cast_shadow", False)