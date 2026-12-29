"""Look test: switch the level to darkness and give one camera a hand-held lantern.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on               (lantern on CAM_02_Path)
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on CAM_13b_Exit  (another camera)
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" off              (back to the sky)

"on" does three things, all undone by "off":
  1. Switches off the template's sky lighting (sun, sky light, atmosphere,
     clouds, fog). The actors stay in the level, only made invisible.
  2. Fixes the exposure, so the eye no longer "adapts" and a dark cave stays
     dark. The values for each place are in scene_exposure.py.
  3. Adds LT_Lantern, a warm point light at about oil-lamp strength, attached
     to the camera like a lamp held low and to the right. Pilot the camera
     (right-click it in the Outliner > Pilot) to look around with it.
Tune by hand: the lantern's Intensity. For exposure see scene_exposure.py.
"""
import importlib
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import held_lantern  # noqa: E402
import scene_exposure  # noqa: E402

SKY_CLASSES = (unreal.DirectionalLight, unreal.SkyLight, unreal.SkyAtmosphere,
               unreal.VolumetricCloud, unreal.ExponentialHeightFog)
TAG = "look_test"
FOLDER = "LookTest"
DEFAULT_CAMERA = "CAM_02_Path"
LANTERN_LUMENS = 200.0                         # an oil lantern gives roughly 100-200 lm
LANTERN_KELVIN = 2500.0                        # flame colour
LANTERN_OFFSET = unreal.Vector(40, 25, -30)    # cm from the camera: ahead, right, down
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(msg):
    unreal.log(f"[lantern_test] {msg}")


def set_sky(visible):
    count = 0
    for actor in actors.get_all_level_actors():
        if isinstance(actor, SKY_CLASSES):
            actor.root_component.set_visibility(visible, True)
            count += 1
    log(f"sky lighting {'on' if visible else 'off'} ({count} actors)")


def remove_test_actors():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for actor in old:
        actors.destroy_actor(actor)
    return len(old)

def add_light(parent, offset):
    lantern = actors.spawn_actor_from_class(unreal.PointLight, parent.get_actor_location())
    lantern.set_actor_label("LT_Lantern")
    light = lantern.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    light.set_editor_property("intensity", LANTERN_LUMENS)
    light.set_editor_property("use_temperature", True)
    light.set_editor_property("temperature", LANTERN_KELVIN)
    light.set_editor_property("attenuation_radius", 2500.0)
    light.set_editor_property("source_radius", 1.5)
    rule = unreal.AttachmentRule.KEEP_WORLD
    lantern.attach_to_actor(parent, "", rule, rule, rule, False)
    lantern.root_component.set_editor_property("relative_location", offset)
    return lantern


def add_lantern(camera):
    """The model with its light, or only the light if the model isn't imported yet."""
    model = importlib.reload(held_lantern)
    parts = model.hold(camera)
    if not parts:
        return [add_light(camera, LANTERN_OFFSET)]
    light = add_light(parts[0], model.FLAME_OFFSET)
    model.draw_shadow(parts, light)
    return [*parts, light]


def find_camera(name):
    for actor in actors.get_all_level_actors():
        if actor.get_actor_label() == name:
            return actor
    unreal.log_error(f"[lantern_test] no actor named {name}; run place_cameras.py first")
    return None


def turn_on(camera_name):
    camera = find_camera(camera_name)
    if camera is None:
        return
    remove_test_actors()
    set_sky(False)
    exposure = importlib.reload(scene_exposure).add()
    for actor in (*exposure, *add_lantern(camera)):
        actor.set_folder_path(FOLDER)
        actor.tags = [unreal.Name(TAG)]
    log(f"lantern on {camera_name}: pilot that camera to look around")


def turn_off():
    removed = remove_test_actors()
    set_sky(True)
    log(f"removed {removed} look-test actors")


def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        turn_on(args[1] if len(args) > 1 else DEFAULT_CAMERA)
    elif args[:1] == ["off"]:
        turn_off()
    else:
        unreal.log_error("[lantern_test] usage: py lantern_test.py on [camera] | off")


if __name__ == "__main__":
    main()