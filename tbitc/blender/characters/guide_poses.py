"""The guide's still poses. The posing tools are shared: tools\\blender\\people\\poser.py."""
from people.grips import LANTERN_HANDLE, REVOLVER


def lantern_ahead(p, reach=0.52):
    """The signal lantern low in front of him. It pulls straight down, so the forearm hangs steeply and the
    wrist stays almost straight. reach: how far ahead the upper arm goes; less, and the sleeve cuts the can."""
    p.aim("clavicle_l", (0.97, -0.16, 0.0))
    p.aim("upperarm_l", (0.28, -reach, -0.81))
    p.aim("lowerarm_l", (0.02, -0.50, -0.86))
    p.aim("hand_l", (0.0, -0.27, -0.96), palm=(-1, 0, 0))
    p.hold("l", LANTERN_HANDLE)


def search(p):
    """Walking through the passages, lantern ahead, listening for the shouts."""
    lantern_ahead(p)
    p.lean("spine_02", 5)
    p.lean("head", -3)
    p.aim("upperarm_r", (-0.26, 0.16, -0.95))
    p.aim("lowerarm_r", (-0.10, -0.24, -0.96))
    p.aim("hand_r", (0.0, -0.20, -0.98), palm=(1, 0.1, 0))
    p.aim("thigh_l", (0.05, -0.30, -0.95))
    p.aim("calf_l", (0.02, 0.06, -1.0))
    p.aim("foot_l", (0.20, -0.90, -0.39))
    p.aim("thigh_r", (-0.05, 0.22, -0.97))
    p.aim("calf_r", (-0.02, 0.50, -0.86))
    p.aim("foot_r", (-0.20, -0.66, -0.72))
    p.move("pelvis", (0, 0, -0.014))


def pistol(p):
    """Scene 14: "had drawn his pistol with the evident intent of despatching the creature"."""
    lantern_ahead(p, 0.72)
    p.lean("spine_03", 14, "Z")
    p.lean("head", 12)
    p.aim("clavicle_r", (-0.95, -0.26, 0.0))
    p.aim("upperarm_r", (-0.26, -0.62, -0.74))
    p.aim("lowerarm_r", (0.14, -0.92, -0.36))
    p.aim("hand_r", (0.10, -0.90, -0.42), palm=(1, 0.1, 0))
    p.hold("r", REVOLVER)
    p.aim("thigh_l", (0.12, -0.22, -0.97))
    p.aim("calf_l", (0.03, 0.08, -1.0))
    p.aim("foot_l", (0.20, -0.86, -0.47))
    p.aim("thigh_r", (-0.14, 0.12, -0.98))
    p.aim("calf_r", (-0.05, 0.22, -0.97))
    p.aim("foot_r", (-0.42, -0.77, -0.47))
    p.move("pelvis", (0, 0, -0.012))


def clutch(p):
    """The end: he grips the hero's coat sleeve and can't look away. The revolver has fallen."""
    lantern_ahead(p, 0.40)
    p.lean("pelvis", 4)
    p.move("pelvis", (0, 0, 0.007))
    p.lean("spine_02", 8)
    p.lean("spine_03", -10, "Z")
    p.lean("neck_01", 6)
    p.lean("head", 14)
    p.aim("clavicle_r", (-0.97, -0.10, 0.08))
    p.aim("upperarm_r", (-0.80, -0.34, -0.50))
    p.aim("lowerarm_r", (-0.72, -0.62, 0.05))
    p.aim("hand_r", (-0.80, -0.55, -0.15), palm=(0, 0.1, -1))
    p.fingers("r", (34, 44, 30), 0.6)


POSES = {"Pose_Search": search, "Pose_Pistol": pistol, "Pose_Clutch": clutch}