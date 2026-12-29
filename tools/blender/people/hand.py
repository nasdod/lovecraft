"""A human hand with nails, and where its knuckles are.

Fine enough for a first-person camera. The sizes are an ordinary man's. When
somebody needs a smaller hand, add a scale argument here that is 1 by default.
"""
import math

from mathutils import Vector

from shapes.curves import blend, steps
from shapes.flesh import ball, limb, melt
from shapes.mesh import new_bmesh
from shapes.solid import rod

# Fingers: place across the palm (towards the thumb), start, bone lengths, thickness, splay in degrees
FINGERS = {"index": (0.030, 0.090, (0.043, 0.026, 0.021), 0.0088, 3.0),
           "middle": (0.010, 0.094, (0.047, 0.030, 0.022), 0.0090, 0.5),
           "ring": (-0.010, 0.090, (0.043, 0.028, 0.021), 0.0086, -2.5),
           "pinky": (-0.029, 0.081, (0.034, 0.021, 0.018), 0.0076, -6.5)}
THUMB = [(0.022, 0.022, 0.009), (0.054, 0.045, 0.018), (0.082, 0.054, 0.025), (0.104, 0.054, 0.029)]
RELAXED = (18, 32, 24)                 # how far each finger joint bends in the rest pose, degrees


def hand_joints(wrist, along, thumb, palm, bend=RELAXED):
    """Where every knuckle is: {finger: [base, middle joint, last joint, tip]}.

    along = towards the fingers, thumb = towards the thumb side, palm = the way
    the palm faces. The skin and the bones both use it, so they always agree.
    """
    along, thumb, palm = (Vector(v).normalized() for v in (along, thumb, palm))
    wrist = Vector(wrist)
    joints = {}
    for name, (sideways, start, bones, _, splay) in FINGERS.items():
        ahead = along * math.cos(math.radians(splay)) + thumb * math.sin(math.radians(splay))
        spot, angle = wrist + along * start + thumb * sideways + palm * 0.001, 0.0
        points = [spot]
        for bone, turn in zip(bones, bend):
            angle += math.radians(turn)
            spot = spot + (ahead * math.cos(angle) + palm * math.sin(angle)) * bone
            points.append(spot)
        joints[name] = points
    joints["thumb"] = [wrist + along * a + thumb * t + palm * p for a, t, p in THUMB]
    return joints


def grip(wrist, along, palm):
    """Middle of the closed fist: the thing he holds goes here."""
    return wrist + along * 0.088 + palm * 0.024


def hand(wrist, along, thumb, palm, bend=RELAXED, faces=5200):
    """One hand with nails: skin is slot 0, nails are slot 1."""
    along, thumb, palm = (Vector(v).normalized() for v in (along, thumb, palm))
    joints = hand_joints(wrist, along, thumb, palm, bend)
    bm = new_bmesh()

    def place(a, t, p):
        return Vector(wrist) + along * a + thumb * t + palm * p
    sizes = {-0.045: (0.021, 0.027), 0.0: (0.019, 0.027), 0.030: (0.018, 0.036), 0.065: (0.015, 0.041), 0.092: (0.010, 0.037)}
    ends = min(sizes), max(sizes)
    path = [place(a, 0.001, 0) for a in steps(*ends, 9)]
    limb(bm, path, lambda t: blend(sizes, ends[0] + (ends[1] - ends[0]) * t), 0, thumb, sides=20, cap=True)
    ball(bm, place(0.036, 0.023, 0.007), 0.0160)                              # ball of the thumb
    ball(bm, place(0.042, -0.022, 0.004), 0.0130)                             # heel of the hand
    nails = []
    for name, points in joints.items():
        thick = FINGERS[name][3] if name in FINGERS else 0.0112
        shape = (1.08, 1.0, 0.92, 0.72) if name in FINGERS else (1.36, 1.14, 0.98, 0.74)
        inside = [points[0] - along * 0.012 + palm * 0.001] if name in FINGERS else []
        radii = ([thick * 1.05] if inside else []) + [thick * k for k in shape]
        # Slightly thinner between the joints than at them.
        path, widths = [], []
        full = inside + points
        for a, b, ra, rb in zip(full, full[1:], radii, radii[1:]):
            path += [a, a.lerp(b, 0.5)]
            widths += [ra, (ra + rb) / 2 * 0.95]
        rod(bm, path + [full[-1]], widths + [radii[-1]], 0, sides=14)
        ball(bm, points[-1], thick * shape[-1], segments=14)
        if name in FINGERS:
            ball(bm, points[0] - palm * 0.0035, thick * 0.92, segments=14)    # knuckle
        ball(bm, points[1], thick * shape[1] * 1.03, segments=14)
        nails.append((points[-2], points[-1], thick * shape[-1], name))
    skin = melt(bm, voxel=0.0016, smooth=5, faces=faces)
    for a, b, r, name in nails:
        ahead = (b - a).normalized()
        back = -palm if name != "thumb" else (thumb * 0.55 - palm * 0.75)
        back = (back - ahead * back.dot(ahead)).normalized()
        across = ahead.cross(back)
        new = ball(skin, (0, 0, 0), (r * 0.74, r * 1.05, r * 0.30), segments=12)
        for v in new:
            x, y, z = v.co
            v.co = b + ahead * (y - r * 0.10) + across * x + back * (r * 0.74 + z - 0.18 * x * x / r)
        for face in {f for v in new for f in v.link_faces}:
            face.material_index = 1
    return skin