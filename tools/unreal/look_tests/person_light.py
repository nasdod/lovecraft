"""A softer lantern light for the person who carries the lantern. Used by eyes_test.py.

His hand is 25 cm from the flame and the rock is metres away. With one light,
the hand and sleeve burn out to white as soon as the rock is bright enough. So:
  LT_Lantern      lights the cave, as before
  LT_PersonLight  lights only him, evenly, at the same place and in the same colour
Unreal's lighting channels keep them apart: the cave is in channel 0, he is in
channel 1. LT_PersonLight hangs on LT_Lantern, so it is hidden together with it.
Tune by hand: LT_PersonLight > Intensity. Then copy the number here.
"""
import unreal

BRIGHTNESS = 3.0                               # no unit: this light doesn't get stronger close by
KELVIN = 2500.0                                # the same flame as LT_Lantern
REACH = 250.0                                  # cm: he is never further from his lantern
FADE = 1.0                                     # lower = more even
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def add(parts, lantern):
    """parts: the meshes of the person. lantern: the actor LT_Lantern."""
    if lantern is None:
        unreal.log_warning("[person_light] no LT_Lantern: he keeps the normal light")
        return None
    for part in parts:
        part.skeletal_mesh_component.set_lighting_channels(False, True, False)
    actor = actors.spawn_actor_from_class(unreal.PointLight, lantern.get_actor_location())
    actor.set_actor_label("LT_PersonLight")
    actor.set_folder_path(lantern.get_folder_path())
    actor.tags = list(lantern.tags)                          # removed together with the lantern
    light = actor.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("use_inverse_squared_falloff", False)
    light.set_editor_property("light_falloff_exponent", FADE)
    light.set_editor_property("intensity", BRIGHTNESS)
    light.set_editor_property("attenuation_radius", REACH)
    light.set_editor_property("use_temperature", True)
    light.set_editor_property("temperature", KELVIN)
    light.set_editor_property("cast_shadows", False)
    light.set_lighting_channels(False, True, False)
    rule = unreal.AttachmentRule.KEEP_WORLD
    actor.attach_to_actor(lantern, "", rule, rule, rule, False)
    return actor