"""An open leather belt holster for revolver.py, about 1900. The grip stays free, the butt points back.

Drawn round the revolver itself, in the revolver's own space (muzzle along +X,
sights up along +Z), then set where the belt is. -Y is the outside.
"""
import math

from mathutils import Vector

from shapes.cloth import cloth, crumple
from shapes.curves import blend, steps
from shapes.solid import lathe, rod

FULL = 2 * math.pi
# Along the barrel: (lower edge, upper edge, half thickness)
POUCH = {0.052: (0.010, 0.0945, 0.0215), 0.085: (0.003, 0.0955, 0.0225), 0.108: (0.018, 0.0945, 0.0215), 0.135: (0.044, 0.0955, 0.0170),
         0.165: (0.0545, 0.0975, 0.0135), 0.200: (0.0575, 0.0990, 0.0120), 0.222: (0.0590, 0.0980, 0.0110)}
END = 0.226
MIDDLE = 0.056                         # height of the belt loop's middle


def pouch_at(x, a, out=0.0):
    """a: angle round the pouch, 0 = the sights' side, positive to the inside."""
    low, high, half = blend(POUCH, x)
    s, c = math.sin(a), math.cos(a)
    up = 0.5 + 0.5 * math.copysign(abs(c) ** 0.8, c)
    x += 0.030 * max(0.0, 1 - (x - 0.052) / 0.05) * (1 - up) ** 1.4            # the mouth slopes: the trigger guard shows a little
    worn = crumple((x, up * 0.09, s), 0.04, 0.0022)
    return Vector((x, (half + out + worn) * math.copysign(abs(s) ** 0.72, s), low - out + (high - low + 2 * out) * up))


def stitches(bm, points, thread):
    for a, b in zip(points[::2], points[1::2]):
        rod(bm, [a, a.lerp(b, 0.72)], 0.0006, thread, sides=5)


def holster(bm, place, leather, metal, thread):
    """place: matrix that moves the revolver into the holster."""
    before = len(bm.verts)
    rows = [[pouch_at(x, a) for a in steps(0, FULL, 49)[:-1]] for x in steps(0.052, 0.222, 26)]
    middle = sum(rows[-1], Vector()) / 48
    for share, x in ((0.80, END - 0.001), (0.45, END + 0.001), (0.05, END + 0.0015)):
        rows.append([Vector((x, middle.y + (p.y - middle.y) * share, middle.z + (p.z - middle.z) * share)) for p in rows[25]])
    cloth(bm, [r[::-1] for r in rows], leather, 0.0028, closed=True)
    # The seam under the trigger: two edges sewn together, with thread on the outside.
    seam = [pouch_at(x, math.pi, 0.0015) for x in steps(0.054, 0.220, 28)]
    rod(bm, seam, 0.0030, leather, sides=12)
    stitches(bm, [pouch_at(x, math.pi + 0.62, 0.0004) for x in steps(0.062, 0.218, 58)], thread)
    rim = [pouch_at(0.0525, a, 0.0004) for a in steps(0, FULL, 49)[:-1]]
    rod(bm, rim, 0.0020, leather, sides=10, closed=True)
    # The loop: from the back of the pouch up, over the belt and down behind it.
    path = [(0.120, 0.0205), (0.085, 0.0240), (0.050, 0.0245), (0.010, 0.0245), (-0.004, 0.0250), (-0.007, 0.0285), (-0.004, 0.0325), (0.040, 0.0330)]
    cloth(bm, [[Vector((x, y, MIDDLE + w)) for w in steps(-0.021, 0.021, 7)] for x, y in path], leather, 0.0025)
    for w in (-0.012, 0.012):                                                  # rivets on the loop
        start = len(bm.verts)
        lathe(bm, [(0, -0.001), (0.0042, -0.001), (0.0040, 0.0008), (0.0024, 0.0018), (0, 0.0021)], metal, 16)
        for v in list(bm.verts)[start:]:
            v.co = Vector((0.041 + v.co.x, 0.0240 - v.co.z, MIDDLE + w + v.co.y))
    for v in list(bm.verts)[before:]:
        v.co = place @ v.co