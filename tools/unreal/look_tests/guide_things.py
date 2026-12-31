"""Gives the guide his can and his revolver, in the holster, in his hand or on the floor, for the look tests. His lantern is beam_lantern.py."""
import math

import unreal

from held_lantern import hang
from stand_person import ground_below, looks

CAN = "/Game/Props/GuideCan/SM_GuideCan"
REVOLVER = "/Game/Props/GuideRevolver/SM_GuideRevolver"
CAN_BONE = "can"
CAN_TURN = -160.0                              # degrees: puts the can's two eyes where the strap ends
FALLEN = 42.0, 34.0                            # cm ahead of him and to his right
FALLEN_TURN = 125.0                            # degrees from where he looks to where the muzzle points
FALLEN_LIFT = 1.8                              # cm: half the revolver's thickness
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def spawn(path, spot, turn):
    """The prop at a spot, or None if it isn't imported yet."""
    if not unreal.EditorAssetLibrary.does_asset_exist(path):
        unreal.log_warning(f"[guide_things] {path} not found: run manage.py sync for it")
        return None
    actor = actors.spawn_actor_from_object(unreal.load_asset(path), spot)
    actor.set_actor_rotation(turn, False)
    actor.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
    actor.set_actor_label(path.split("/")[-1])
    return actor


def hang_can(person):
    """The can on its strap. It hangs, so it stays upright whatever he does."""
    turn = unreal.Rotator(roll=0.0, pitch=0.0, yaw=looks(person) + CAN_TURN)
    can = spawn(CAN, person.skeletal_mesh_component.get_socket_location(CAN_BONE), turn)
    if can:
        hang(can, person, unreal.Vector(0, 0, 0), CAN_BONE)
        can.root_component.set_absolute(False, True, False)
        can.root_component.set_editor_property("relative_rotation", turn)
    return [can] if can else []


def give_revolver(person, bone):
    """The revolver at the bone holster or gun. Two more bones there show its muzzle side and its upper side."""
    body = person.skeletal_mesh_component
    spot, ahead, up = (body.get_socket_location(name) for name in (bone, f"{bone}_ahead", f"{bone}_up"))
    gun = spawn(REVOLVER, spot, unreal.MathLibrary.make_rot_from_xz(ahead - spot, up - spot))
    if gun:
        rule = unreal.AttachmentRule.KEEP_WORLD
        gun.attach_to_actor(person, bone, rule, rule, rule, False)
    return [gun] if gun else []


def drop_revolver(person):
    """The revolver on the floor beside him, lying on its side along the slope of the rock."""
    def ground(x, y):
        return unreal.Vector(x, y, ground_below(unreal.Vector(x, y, feet.z + 80.0)))
    feet, yaw = person.get_actor_location(), math.radians(looks(person))
    ahead, right = FALLEN
    x = feet.x + ahead * math.cos(yaw) - right * math.sin(yaw)
    y = feet.y + ahead * math.sin(yaw) + right * math.cos(yaw)
    points = yaw + math.radians(FALLEN_TURN)
    spot = ground(x, y)
    muzzle = ground(x + 10 * math.cos(points), y + 10 * math.sin(points)) - spot
    across = ground(x - 10 * math.sin(points), y + 10 * math.cos(points)) - spot
    up = unreal.MathLibrary.normal(unreal.MathLibrary.cross_vector_vector(muzzle, across))
    gun = spawn(REVOLVER, spot + up * FALLEN_LIFT, unreal.MathLibrary.make_rot_from_xy(muzzle, up))
    return [gun] if gun else []