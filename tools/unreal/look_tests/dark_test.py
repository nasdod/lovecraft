"""Look test: the hero's lantern is out and his eyes have got used to the dark.

Run inside Unreal, Output Log, Cmd box set to "Cmd", after lantern_test.py on:
  py "D:/lovecraft/tools/unreal/look_tests/dark_test.py" on                    (at CAM_07_HeroSpot)
  py "D:/lovecraft/tools/unreal/look_tests/dark_test.py" on CAM_07_HeroSpot 0.8   (brighter)
  py "D:/lovecraft/tools/unreal/look_tests/dark_test.py" off                   (lantern back)

"on" hides the lantern and adds LT_DarkSight, a faint light near the hero's
eyes. It isn't a real lamp: it has no shadows and no shine, and it fades evenly
instead of making a bright spot, so nearby rock shows and the rest stays black.
This is the look at the end. The slow fade from black comes later, in the game.
"""
import sys

import unreal

TAG = "look_test_dark"
FOLDER = "LookTest"
LANTERN = "LT_Lantern"
GLOWING = ("SM_HeroLantern_Flame", "SM_HeroLantern_Globe")    # these shine by themselves
DEFAULT_CAMERA = "CAM_07_HeroSpot"
BRIGHTNESS = 0.4                               # first guess; the third word on the command line overrides it
KELVIN = 4000.0                                # same as the camera's white, so grey rock looks grey
REACH = 450.0                                  # cm: beyond this it is black
FADE = 2.0                                     # how fast it dies away: lower = more even
OFFSET = unreal.Vector(0, -60, 60)             # cm from the eyes: left and up, so stones show their shape
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(msg):
    unreal.log(f"[dark_test] {msg}")


def find(label):
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == label:
            return actor
    return None


def show_lantern(visible):
    lantern = find(LANTERN)
    for actor in (lantern, *map(find, GLOWING)):
        if actor:
            actor.root_component.set_visibility(visible, True)
    return lantern is not None


def remove():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for actor in old:
        actors.destroy_actor(actor)
    return len(old)


def add_dark_sight(camera, brightness):
    actor = actors.spawn_actor_from_class(unreal.PointLight, camera.get_actor_location())
    actor.set_actor_label("LT_DarkSight")
    actor.set_folder_path(FOLDER)
    actor.tags = [unreal.Name(TAG)]
    light = actor.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("use_inverse_squared_falloff", False)   # no bright spot close by
    light.set_editor_property("light_falloff_exponent", FADE)
    light.set_editor_property("intensity", brightness)
    light.set_editor_property("attenuation_radius", REACH)
    light.set_editor_property("use_temperature", True)
    light.set_editor_property("temperature", KELVIN)
    light.set_editor_property("specular_scale", 0.0)
    light.set_editor_property("cast_shadows", False)
    light.set_lighting_channels(True, True, False)                   # the cave, and the hero in eyes_test.py
    rule = unreal.AttachmentRule.KEEP_WORLD
    actor.attach_to_actor(camera, "", rule, rule, rule, False)
    actor.root_component.set_editor_property("relative_location", OFFSET)


def turn_on(camera_name, brightness):
    camera = find(camera_name)
    if camera is None:
        unreal.log_error(f"[dark_test] no actor named {camera_name}: sync the scene first")
        return
    remove()
    if not show_lantern(False):
        unreal.log_warning("[dark_test] no lantern found: run lantern_test.py on first, it switches the sky off")
    add_dark_sight(camera, brightness)
    log(f"dark sight on {camera_name}, brightness {brightness}")


def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        turn_on(args[1] if len(args) > 1 else DEFAULT_CAMERA, float(args[2]) if len(args) > 2 else BRIGHTNESS)
    elif args[:1] == ["off"]:
        removed = remove()
        show_lantern(True)
        log(f"removed {removed} light(s), lantern back on")
    else:
        unreal.log_error("[dark_test] usage: py dark_test.py on [camera] [brightness] | off")


if __name__ == "__main__":
    main()