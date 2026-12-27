"""Look test: switch the level to darkness and give one camera a hand-held lantern.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on               (lantern on CAM_02_Path)
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on CAM_13b_Exit  (another camera)
  py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" off              (back to the sky)

"on" does three things, all undone by "off":
  1. Switches off the template's sky lighting (sun, sky light, atmosphere,
     clouds, fog). The actors stay in the level, only made invisible.
  2. Adds PPV_LookTest, an unbound Post Process Volume with fixed exposure,
     so the eye no longer "adapts" and a dark cave stays dark.
  3. Adds LT_Lantern, a warm point light at about oil-lamp strength, attached
     to the camera like a lamp held low and to the right. Pilot the camera
     (right-click it in the Outliner > Pilot) to look around with it.
Tune by hand: the lantern's Intensity, and PPV_LookTest > Exposure Compensation.
"""
import sys

import unreal

SKY_CLASSES = (unreal.DirectionalLight, unreal.SkyLight, unreal.SkyAtmosphere,
               unreal.VolumetricCloud, unreal.ExponentialHeightFog)
TAG = "look_test"
FOLDER = "LookTest"
DEFAULT_CAMERA = "CAM_02_Path"
LANTERN_LUMENS = 200.0                         # an oil lantern gives roughly 100-200 lm
LANTERN_KELVIN = 2500.0                        # flame colour
CAMERA_KELVIN = 4000.0                         # camera's white balance: 6500 = none, 2500 = flame looks white
LANTERN_OFFSET = unreal.Vector(40, 25, -30)    # cm from the camera: ahead, right, down
EXPOSURE_BIAS = 1                          # brighter: raise; darker: lower (in stops)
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


def add_exposure_volume():
    ppv = actors.spawn_actor_from_class(unreal.PostProcessVolume, unreal.Vector(0, 0, 0))
    ppv.set_actor_label("PPV_LookTest")
    ppv.set_editor_property("unbound", True)
    s = ppv.get_editor_property("settings")
    s.set_editor_property("override_auto_exposure_method", True)
    s.set_editor_property("auto_exposure_method", unreal.AutoExposureMethod.AEM_MANUAL)
    s.set_editor_property("override_white_temp", True)
    s.set_editor_property("white_temp", CAMERA_KELVIN)
    s.set_editor_property("override_auto_exposure_apply_physical_camera_exposure", True)
    s.set_editor_property("auto_exposure_apply_physical_camera_exposure", False)
    s.set_editor_property("override_auto_exposure_bias", True)
    s.set_editor_property("auto_exposure_bias", EXPOSURE_BIAS)
    ppv.set_editor_property("settings", s)
    return ppv


def add_lantern(camera):
    lantern = actors.spawn_actor_from_class(unreal.PointLight, camera.get_actor_location())
    lantern.set_actor_label("LT_Lantern")
    light = lantern.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    light.set_editor_property("intensity", LANTERN_LUMENS)
    light.set_editor_property("use_temperature", True)
    light.set_editor_property("temperature", LANTERN_KELVIN)
    light.set_editor_property("attenuation_radius", 2500.0)
    light.set_editor_property("source_radius", 3.0)
    rule = unreal.AttachmentRule.KEEP_WORLD
    lantern.attach_to_actor(camera, "", rule, rule, rule, False)
    lantern.root_component.set_editor_property("relative_location", LANTERN_OFFSET)
    return lantern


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
    for actor in (add_exposure_volume(), add_lantern(camera)):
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