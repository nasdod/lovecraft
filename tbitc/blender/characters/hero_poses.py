"""The hero's still poses: they test the skeleton, and animations can start from them.

Each pose becomes a Blender action. In Blender: select the Armature, then pick
the action in the Action Editor (Dope Sheet). The posing tools are shared:
tools\\blender\\people\\poser.py.
"""
from people.grips import WOODEN_HANDLE

HOLD = (34, 44, 30)                    # fingers round a stone


def carry(p):
    """Walking light: lantern low at his left side."""
    p.aim("upperarm_l", (0.24, 0.04, -0.97))
    p.aim("lowerarm_l", (0.10, -0.24, -0.97))
    p.aim("hand_l", (0.04, -0.08, -1.0), palm=(-1, 0, 0))
    p.hold("l", WOODEN_HANDLE)
    p.aim("upperarm_r", (-0.22, 0.06, -0.97))
    p.aim("lowerarm_r", (-0.08, -0.26, -0.96))
    p.aim("hand_r", (0.0, -0.16, -1.0), palm=(1, 0.1, 0))

def lantern_up(p):
    """First person: the lantern held up ahead, the other hand feeling the way."""
    p.aim("clavicle_l", (0.95, -0.22, 0.05))
    p.aim("upperarm_l", (0.40, -0.90, -0.12))
    p.aim("lowerarm_l", (-0.16, -0.80, 0.58))
    p.aim("hand_l", (-0.12, -0.93, 0.34), palm=(0, -0.34, -0.93))
    p.hold("l", WOODEN_HANDLE)
    p.aim("upperarm_r", (-0.30, -0.70, -0.62))
    p.aim("lowerarm_r", (0.10, -0.90, 0.42))
    p.aim("hand_r", (0.12, -0.96, 0.24), palm=(0.55, -0.30, -0.75))
    p.lean("head", 6)

def two_stones(p):
    """First person, scene 10: a stone in each hand, "one in each hand for immediate use"."""
    for side, s in ((1, "l"), (-1, "r")):
        p.aim(f"upperarm_{s}", (side * 0.26, -0.44, -0.86))
        p.aim(f"lowerarm_{s}", (-side * 0.26, -0.86, 0.42))
        p.aim(f"hand_{s}", (-side * 0.22, -0.90, 0.36), palm=(-side * 0.62, 0.20, 0.76))
        p.fingers(s, HOLD, 0.30)
    p.lean("head", 10)


def throw(p):
    """Scene 11: right arm back with a stone, left arm out for balance."""
    p.lean("spine_01", -5)
    p.lean("spine_02", -5)
    p.lean("spine_03", -28, "Z")
    p.aim("clavicle_r", (-0.93, 0.18, 0.32))
    p.aim("upperarm_r", (-0.86, 0.36, 0.36))
    p.aim("lowerarm_r", (-0.10, 0.42, 0.90))
    p.aim("hand_r", (0.0, 0.62, 0.78), palm=(0, -0.7, 0.6))
    p.fingers("r", HOLD, 0.30)
    p.aim("upperarm_l", (0.42, -0.76, -0.48))
    p.aim("lowerarm_l", (0.02, -0.97, 0.20))
    p.aim("hand_l", (0.0, -1.0, 0.0), palm=(-0.4, 0, -0.9))
    p.aim("thigh_l", (0.10, -0.34, -0.93))
    p.aim("calf_l", (0.03, 0.02, -1.0))
    p.aim("foot_l", (0.15, -0.92, -0.34))
    p.aim("thigh_r", (-0.16, 0.22, -0.96))
    p.aim("calf_r", (-0.06, 0.44, -0.90))
    p.aim("foot_r", (-0.35, -0.75, -0.62))
    p.move("pelvis", (0, 0, -0.035))
    p.lean("head", 24, "Z")


def kneel(p):
    """Scene 14: down on both knees at the guide's feet."""
    p.move("pelvis", (0, 0.10, -0.445))
    for side, s in ((1, "l"), (-1, "r")):
        p.aim(f"thigh_{s}", (side * 0.10, -0.30, -0.95))
        p.aim(f"calf_{s}", (side * 0.02, 1.0, -0.03))
        p.aim(f"foot_{s}", (side * 0.05, 0.72, -0.62))
    p.lean("pelvis", 8)
    p.lean("spine_01", 10)
    p.lean("spine_02", 12)
    p.lean("spine_03", 10)
    p.lean("neck_01", 8)
    p.lean("head", 8)
    for side, s in ((1, "l"), (-1, "r")):
        p.aim(f"upperarm_{s}", (side * 0.16, -0.62, -0.77))
        p.aim(f"lowerarm_{s}", (-side * 0.10, -0.80, -0.60))
        p.aim(f"hand_{s}", (0, -0.98, -0.15), palm=(0, 0.1, -1))


POSES = {"Pose_Carry": carry, "Pose_LanternUp": lantern_up, "Pose_TwoStones": two_stones,
         "Pose_Throw": throw, "Pose_Kneel": kneel}