"""Look test: the tourist party on the path, as stand-ins with lanterns.

Run inside Unreal, Output Log, Cmd box set to "Cmd", after lantern_test.py on
(that one switches the sky off and gives the hero, the camera, his lantern):
  py "D:/lovecraft/tools/unreal/look_tests/group_test.py" on          (guide leads at x = -24 m)
  py "D:/lovecraft/tools/unreal/look_tests/group_test.py" on -40      (the party further down the trail)
  py "D:/lovecraft/tools/unreal/look_tests/group_test.py" off

Places the guide and 5 tourists (2 women, 3 men) along the trail, walking
west, away from CAM_02_Path. Each is a grey cylinder of their height with a
lard-oil lamp held low at their side. Only the guide's lamp casts shadows;
the tourists' lamps light without shadows, which is much cheaper.
Tune: LUMENS / KELVIN below, or select a GT_Lamp_* light and change it in Details.
"""
import sys

import unreal

TAG = "look_test_group"
FOLDER = "LookTest/Group"
CYLINDER = "/Engine/BasicShapes/Cylinder"      # 100 cm wide, 100 cm tall, pivot in the middle
# The trail's centre line from patch_blockout.py, Blender metres (x, y).
TRAIL_POINTS = ((-70.0, 10.5), (-48.0, 13.0), (-26.0, 11.0), (-8.0, 12.0), (8.0, 11.5), (30.0, 10.0))
Y_SIGN = -1.0                                  # Unreal Y = -Blender Y (place_cameras.py found this)
# name, metres behind the guide, metres left(+)/right(-) of the trail centre, height in m
PARTY = (
    ("Guide", 0.0, 0.0, 1.80),
    ("Man1", 3.0, 0.5, 1.75),
    ("Woman1", 4.5, -0.5, 1.60),
    ("Man2", 6.0, 0.4, 1.70),
    ("Woman2", 7.5, -0.3, 1.62),
    ("Man3", 9.5, 0.2, 1.78),
)
LUMENS = {"Guide": 150.0}                      # everyone else: TOURIST_LUMENS
TOURIST_LUMENS = 70.0                          # a small lard-oil lamp
KELVIN = 2200.0                                # a smokier flame than the hero's 2500 K
LAMP_HEIGHT = 0.75                             # m above the floor: carried by hand, low
LAMP_SIDE = 0.35                               # m out to the side of the body
DEFAULT_LEAD_X = -24.0                         # where the guide is, Blender metres
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def log(msg):
    unreal.log(f"[group_test] {msg}")


def trail_y(x):
    """Trail centre y at x, by straight lines between TRAIL_POINTS."""
    for (x0, y0), (x1, y1) in zip(TRAIL_POINTS, TRAIL_POINTS[1:]):
        if x0 <= x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return TRAIL_POINTS[0][1] if x < TRAIL_POINTS[0][0] else TRAIL_POINTS[-1][1]


def cm(x, y, z):
    return unreal.Vector(x * 100.0, y * Y_SIGN * 100.0, z * 100.0)


def tag(actor, label):
    actor.set_actor_label(label)
    actor.set_folder_path(FOLDER)
    actor.tags = [unreal.Name(TAG)]


def add_person(name, x, y, height):
    mesh = unreal.EditorAssetLibrary.load_asset(CYLINDER)
    body = actors.spawn_actor_from_object(mesh, cm(x, y, height / 2))
    body.set_actor_scale3d(unreal.Vector(0.45, 0.35, height))
    tag(body, f"GT_{name}")
    return body


def add_lamp(name, x, y):
    # The party walks west (-X), so their right hand is towards Blender +Y.
    lamp = actors.spawn_actor_from_class(unreal.PointLight, cm(x, y + LAMP_SIDE, LAMP_HEIGHT))
    light = lamp.point_light_component
    light.set_mobility(unreal.ComponentMobility.MOVABLE)
    light.set_editor_property("intensity_units", unreal.LightUnits.LUMENS)
    light.set_editor_property("intensity", LUMENS.get(name, TOURIST_LUMENS))
    light.set_editor_property("use_temperature", True)
    light.set_editor_property("temperature", KELVIN)
    light.set_editor_property("attenuation_radius", 1800.0)
    light.set_editor_property("source_radius", 3.0)
    light.set_editor_property("cast_shadows", name == "Guide")
    tag(lamp, f"GT_Lamp_{name}")


def remove():
    old = [a for a in actors.get_all_level_actors() if a.actor_has_tag(TAG)]
    for actor in old:
        actors.destroy_actor(actor)
    return len(old)


def turn_on(lead_x):
    remove()
    for name, behind, side, height in PARTY:
        x = lead_x + behind                    # walking west: the others are east of the guide
        y = trail_y(x) + side
        add_person(name, x, y, height)
        add_lamp(name, x, y)
    log(f"party of {len(PARTY)} placed, guide at x = {lead_x} m; pilot CAM_02_Path to see them")


def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        turn_on(float(args[1]) if len(args) > 1 else DEFAULT_LEAD_X)
    elif args[:1] == ["off"]:
        log(f"removed {remove()} actors")
    else:
        unreal.log_error("[group_test] usage: py group_test.py on [guide_x] | off")


if __name__ == "__main__":
    main()