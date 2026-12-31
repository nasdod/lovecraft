"""A person's skeleton: the same bones for everyone, in different sizes.

Bone names follow Unreal's mannequin (pelvis, spine_01, upperarm_l, ...), so
Unreal tools recognise them and people can share animations.
Which bone moves what is in weights.py. Extra bones that move no skin:
  eyes            where the first-person camera sits
  grip_l, grip_r  middle of the closed fist: a lantern or a stone goes here
A person stands on z = 0, faces -Y, arms a little away from the body (A-pose).
"""
import math
from dataclasses import dataclass

import bpy
from mathutils import Matrix, Vector

from people.hand import FINGERS, grip, hand_joints

SPINE = ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head")
HELPERS = ("root", "eyes", "grip_l", "grip_r")          # never move skin


@dataclass(frozen=True)
class Sizes:
    """Where one person's joints are, in metres. Points are for the left side (+X)."""
    spine: tuple                       # heights: one per bone in SPINE, then the top of the head
    eyes: tuple
    collarbone: tuple                  # its inner end
    shoulder: tuple
    upper_arm: float
    forearm: float
    hip: tuple
    knee: tuple
    ankle: tuple
    foot: tuple                        # where the foot turns outwards, on the ground
    ball: tuple                        # ball of the foot and toe tip, measured from `foot`
    toe: tuple
    foot_turn: float = 9.0             # degrees
    arm_out: float = 38.0              # rest pose: arm away from the body, degrees
    arm_bend: float = 14.0             # rest pose: elbow bent forward, degrees
    spine_y: float = 0.004
    neck_y: float = 0.008


def mirrored(point, side):
    """The same point on the left (side 1) or the right (side -1)."""
    return Vector((side * point[0], point[1], point[2]))


def arm(sizes, side):
    """Shoulder, elbow and wrist of one arm."""
    out, bend = math.radians(sizes.arm_out), math.radians(sizes.arm_bend)
    upper = Vector((side * math.sin(out), 0.06, -math.cos(out))).normalized()
    fore = (upper * math.cos(bend) + Vector((0, -1, 0)) * math.sin(bend)).normalized()
    shoulder = mirrored(sizes.shoulder, side)
    elbow = shoulder + upper * sizes.upper_arm
    return shoulder, elbow, elbow + fore * sizes.forearm


def hand_frame(joints, side):
    """Directions of the hand: along the fingers, to the thumb, out of the palm."""
    _, elbow, wrist = joints
    along = (wrist - elbow).normalized()
    front = Vector((0, -1, 0))
    thumb = (front - along * along.dot(front)).normalized()
    palm = along.cross(thumb) * side                  # both palms face the body
    return along, thumb, palm if palm.x * side < 0 else -palm


def leg(sizes, side):
    """Hip, knee, ankle, ball of the foot, toe tip."""
    turn = Matrix.Translation(mirrored(sizes.foot, side)) @ Matrix.Rotation(side * math.radians(sizes.foot_turn), 4, "Z")
    return [*(mirrored(p, side) for p in (sizes.hip, sizes.knee, sizes.ankle)),
            turn @ Vector(sizes.ball), turn @ Vector(sizes.toe)]


def bones(sizes):
    """[(name, parent, head, tail)] of the whole person."""
    out = [("root", None, Vector((0, 0, 0)), Vector((0, 0, 0.10)))]
    parent = "root"
    for name, z, top in zip(SPINE, sizes.spine, sizes.spine[1:]):
        y = sizes.neck_y if name in ("neck_01", "head") else sizes.spine_y
        out.append((name, parent, Vector((0, y, z)), Vector((0, y, top))))
        parent = name
    eyes = Vector(sizes.eyes)
    out.append(("eyes", "head", eyes, eyes + Vector((0, -0.04, 0))))
    for side, s in ((1, "l"), (-1, "r")):
        shoulder, elbow, wrist = arm(sizes, side)
        along, thumb, palm = hand_frame((shoulder, elbow, wrist), side)
        out += [(f"clavicle_{s}", "spine_03", mirrored(sizes.collarbone, side), shoulder),
                (f"upperarm_{s}", f"clavicle_{s}", shoulder, elbow),
                (f"lowerarm_{s}", f"upperarm_{s}", elbow, wrist),
                (f"hand_{s}", f"lowerarm_{s}", wrist, wrist + along * 0.085)]
        hold = grip(wrist, along, palm)
        out.append((f"grip_{s}", f"hand_{s}", hold, hold + thumb * 0.04))
        for finger, points in hand_joints(wrist, along, thumb, palm).items():
            up = f"hand_{s}"
            for k, (a, b) in enumerate(zip(points, points[1:]), 1):
                name = f"{finger}_0{k}_{s}"
                out.append((name, up, a, b))
                up = name
        hip, knee, ankle, ball, toe = leg(sizes, side)
        out += [(f"thigh_{s}", "pelvis", hip, knee), (f"calf_{s}", f"thigh_{s}", knee, ankle),
                (f"foot_{s}", f"calf_{s}", ankle, ball), (f"ball_{s}", f"foot_{s}", ball, toe)]
    return out

def holder(name, parent, spot, ahead, up):
    """Three small bones that say exactly how a prop hangs there, for build(extra=...).

    name is its origin; name_ahead lies towards its +X, name_up towards its +Z.
    Unreal reads only their positions, so it doesn't matter how each program turns bones.
    """
    spot, tiny = Vector(spot), Vector((0, 0, 0.02))
    return [(name, parent, spot, spot + tiny)] + [
        (f"{name}_{way}", name, spot + Vector(to) * 0.10, spot + Vector(to) * 0.10 + tiny)
        for way, to in (("ahead", ahead), ("up", up))]

def build(col, name, sizes, extra=()):
    """Make the armature. extra = more bones, [(name, parent, head, tail)]: a hat that can fall off.

    The object is called Armature: Unreal then leaves it out of the bone list.
    """
    data = bpy.data.armatures.new(name)
    data.display_type = "STICK"
    rig = bpy.data.objects.new("Armature", data)
    rig.show_in_front = True
    col.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")
    palms = {s: hand_frame(arm(sizes, side), side)[2] for side, s in ((1, "l"), (-1, "r"))}
    for bone_name, parent, head, tail in [*bones(sizes), *extra]:
        head, tail = Vector(head), Vector(tail)
        bone = data.edit_bones.new(bone_name)
        bone.head, bone.tail = head, tail
        bone.parent = data.edit_bones[parent] if parent else None
        bone.use_deform = bone_name not in HELPERS
        if bone_name.split("_")[0] in (*FINGERS, "thumb", "hand", "grip"):
            bone.align_roll(palms[bone_name[-1]])        # local Z out of the palm
        else:
            bone.align_roll(Vector((0, -1, 0)) if abs((tail - head).normalized().y) < 0.9 else Vector((0, 0, 1)))
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig