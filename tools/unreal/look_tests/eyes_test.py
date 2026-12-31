"""Look test: the cave through the hero's own eyes, his lantern in his hand.

Run inside Unreal, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/look_tests/eyes_test.py" on
  py "D:/lovecraft/tools/unreal/look_tests/eyes_test.py" on CAM_07_HeroSpot                    another place
  py "D:/lovecraft/tools/unreal/look_tests/eyes_test.py" on CAM_07_HeroSpot Pose_LanternUp 12  look 12 degrees lower
  py "D:/lovecraft/tools/unreal/look_tests/eyes_test.py" off                                   back to the sky

The hero stands on the floor under the named camera and looks the same way. A
new camera, CAM_Eyes, hangs on his bone "eyes" and the viewport looks through it.
His head and hat are hidden, or we would see them from inside. Their shadows stay.
Hold the right mouse button to turn the head. The W, A, S, D keys would move the
camera out of his head: run "on" again to put it back.
Poses: Pose_LanternUp, Pose_Carry, Pose_TwoStones, Pose_Throw, Pose_Kneel.
"""
import importlib
import math
import sys
from pathlib import Path

import unreal

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "importers")]  # so Unreal finds the files it shares
import dark_test  # noqa: E402
import hero_test  # noqa: E402
import lantern_test  # noqa: E402
import person_light  # noqa: E402
import place_cameras  # noqa: E402
import stand_person  # noqa: E402

for module in (stand_person, hero_test, person_light):       # Unreal remembers old versions of these files
    importlib.reload(module)

CAMERA = "CAM_Eyes"
BONE = "eyes"
BODY = "SK_Hero_Body"
UNSEEN = ("SK_Hero_Head", "SK_Hero_Hat")
LENS = {"sensor_mm": 36.0, "lens_mm": 18.0}    # 90 degrees from side to side, like the arena cameras
DEFAULT_PLACE = "CAM_02_Path"
DEFAULT_POSE = "Pose_LanternUp"
DEFAULT_LOOK_DOWN = 0.0                        # degrees below where the pose already looks
LOWEST = 57.0                                  # degrees: as far down as he looks in the game
CHEST_BACK = 2.0                               # cm the camera moves back there, so his chest shows; 5 shows the open neck
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
viewport = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)


def hide_from_him(part):
    """Not drawn any more, but it still casts its shadow."""
    part.skeletal_mesh_component.set_cast_hidden_shadow(True)
    part.skeletal_mesh_component.set_visibility(False)


def gaze(body, looks):
    """(yaw, pitch) of his eyes in this pose, degrees. looks: the direction he stands in."""
    along = unreal.MathLibrary.get_right_vector(body.skeletal_mesh_component.get_socket_rotation(BONE))
    ahead = along.x * math.cos(math.radians(looks)) + along.y * math.sin(math.radians(looks))
    if abs(ahead) < 0.3:                                     # the bone should point out of his face
        unreal.log_warning("[eyes_test] can't read where the eyes look: the camera looks straight ahead")
        return looks, 0.0
    sign = math.copysign(1.0, ahead)                         # the import can turn the bone round
    up = max(-1.0, min(1.0, sign * along.z))
    return math.degrees(math.atan2(sign * along.y, sign * along.x)), math.degrees(math.asin(up))


def add_camera(body, looks, look_down):
    yaw, pitch = gaze(body, looks)
    eyes = body.skeletal_mesh_component.get_socket_location(BONE)
    turn = unreal.Rotator(roll=0.0, pitch=pitch - look_down, yaw=yaw)
    back = CHEST_BACK * max(0.0, min(1.0, (look_down - pitch) / LOWEST))
    spot = unreal.Vector(eyes.x - back * math.cos(math.radians(yaw)), eyes.y - back * math.sin(math.radians(yaw)), eyes.z)
    camera = actors.spawn_actor_from_class(unreal.CineCameraActor, spot, turn)
    camera.set_actor_label(CAMERA)
    camera.set_folder_path(lantern_test.FOLDER)
    camera.tags = [unreal.Name(lantern_test.TAG)]
    place_cameras.setup_lens(camera, LENS)
    rule = unreal.AttachmentRule.KEEP_WORLD
    camera.attach_to_actor(body, BONE, rule, rule, rule, False)
    unreal.log(f"[eyes_test] eyes {eyes.z - body.get_actor_location().z:.0f} cm above his feet, "
               f"looking {-(pitch - look_down):.0f} degrees down")
    return camera


def clear():
    viewport.eject_pilot_level_actor()                       # let go of CAM_Eyes before it is deleted
    dark_test.remove()
    hero_test.remove()


def turn_on(place_name, pose, look_down):
    spot = hero_test.find(place_name)
    if spot is None or place_name == CAMERA:
        unreal.log_error(f"[eyes_test] {place_name} can't be used: name a camera that manage.py placed")
        return
    clear()
    looks = spot.get_actor_rotation().yaw
    hero = hero_test.stand(stand_person.ahead_of(spot, 0.0), looks, pose)
    if not hero:
        return
    lantern_test.turn_on(BODY)                               # dark cave, exposure, lantern in his hand
    person_light.add(hero, hero_test.find("LT_Lantern"))
    for part in hero:
        if part.get_actor_label() in UNSEEN:
            hide_from_him(part)
    viewport.pilot_level_actor(add_camera(hero[0], looks, look_down))
    unreal.log(f"[eyes_test] {pose} at {place_name}")


def main():
    args = sys.argv[1:]
    if args[:1] == ["on"]:
        turn_on(args[1] if len(args) > 1 else DEFAULT_PLACE, args[2] if len(args) > 2 else DEFAULT_POSE,
                float(args[3]) if len(args) > 3 else DEFAULT_LOOK_DOWN)
    elif args[:1] == ["off"]:
        clear()
        lantern_test.turn_off()
    else:
        unreal.log_error("[eyes_test] usage: py eyes_test.py on [camera] [pose] [look down] | off")


if __name__ == "__main__":
    main()