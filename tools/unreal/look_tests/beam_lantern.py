"""The guide's lantern with its beam, for the look tests. Used by beam_test.py and guide_test.py.

The strap carries the other parts and the light, as in held_lantern.py. The
light is one spot light in front of the lens: no glowing glass and no visible
rays in the air, only a beam that lights what it falls on.
"""
import unreal

from held_lantern import LEFT_HAND, hang
from stand_person import looks

FOLDER = "/Game/Props/GuideLantern"
PREFIX = "SM_GuideLantern_"
PARTS = ("Handle", "Body", "Lens", "Flame")    # the strap first: everything hangs on it
SEE_THROUGH = ("Lens", "Flame")
HAND_OFFSET = unreal.Vector(45, 25, -10)       # cm from the camera: ahead, right, down
LENS_OFFSET = unreal.Vector(12, 0, -24.5)      # cm from the strap to just in front of the lens

BEAM_CANDELAS = 150.0                          # the hero's lantern has about 16 in every direction
BEAM_KELVIN = 2500.0                           # flame colour, the same as the hero's
BEAM_ANGLE = 22.0                              # degrees from the middle of the beam to its edge
BEAM_CORE = 5.0                                # full brightness up to here, then it fades to the edge
BEAM_REACH = 3000.0                            # cm
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def spawn(part, location):
    actor = actors.spawn_actor_from_object(unreal.load_asset(f"{FOLDER}/{PREFIX}{part}"), location)
    actor.set_actor_label(PREFIX + part)
    body = actor.static_mesh_component
    body.set_mobility(unreal.ComponentMobility.MOVABLE)
    if part in SEE_THROUGH:
        body.set_editor_property("cast_shadow", False)
        body.set_editor_property("affect_dynamic_indirect_lighting", False)   # only LT_Beam gives light
    if part == "Lens":
        body.set_editor_property("translucency_sort_priority", 1)             # glass is drawn over the flame
    return actor


def add_beam(handle):
    actor = actors.spawn_actor_from_class(unreal.SpotLight, handle.get_actor_location())
    actor.set_actor_label("LT_Beam")
    light = actor.spot_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    for key, value in {"intensity_units": unreal.LightUnits.CANDELAS, "intensity": BEAM_CANDELAS,
                       "use_temperature": True, "temperature": BEAM_KELVIN,
                       "outer_cone_angle": BEAM_ANGLE, "inner_cone_angle": BEAM_CORE,
                       "attenuation_radius": BEAM_REACH, "source_radius": 3.0}.items():
        light.set_editor_property(key, value)
    hang(actor, handle, LENS_OFFSET)
    actor.root_component.set_editor_property("relative_rotation", unreal.Rotator(0.0, 0.0, 0.0))   # a new one looks down
    return actor


def make(location):
    """The whole lantern with its beam, looking along +X. The strap is the first one; [] if not imported."""
    if not all(unreal.EditorAssetLibrary.does_asset_exist(f"{FOLDER}/{PREFIX}{p}") for p in PARTS):
        unreal.log_error("[beam_lantern] no lantern model yet: run manage.py sync guide_lantern")
        return []
    made = [spawn(part, location) for part in PARTS]
    for actor in made[1:]:
        hang(actor, made[0], unreal.Vector(0, 0, 0))
    return [*made, add_beam(made[0])]


def hold(holder):
    """In the hand of a person, or of whoever looks through a camera: always upright, the beam ahead."""
    made = make(holder.get_actor_location())
    if made:
        handle = made[0]
        if isinstance(holder, unreal.SkeletalMeshActor):
            hang(handle, holder, unreal.Vector(0, 0, 0), LEFT_HAND)
            yaw = looks(holder)
        else:
            hang(handle, holder, HAND_OFFSET)
            yaw = holder.get_actor_rotation().yaw
        handle.root_component.set_absolute(False, True, False)
        handle.root_component.set_editor_property("relative_rotation", unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw))
    return made


def place(location, yaw):
    """Hanging still in the air at this spot, the beam along yaw."""
    made = make(location)
    if made:
        made[0].set_actor_rotation(unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw), False)
    return made