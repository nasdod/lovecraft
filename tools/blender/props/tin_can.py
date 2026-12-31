"""A round tin can with a lid, carried on a strap: about 18 cm high, 15 cm wide.

Cave guides carried one like this, probably with spare lamp oil. The origin is in the middle,
at the height of the two eyes on its sides, where the strap pulls. The strap
belongs to whoever wears it, so it isn't here.
"""
import math

from shapes.curves import steps
from shapes.mesh import finish, new_bmesh
from shapes.plate import plate
from shapes.solid import dent, lathe, rod

SLOTS = {"M_TinCan_Tin": (0.55, 0.54, 0.50, 1.0)}

RADIUS, HEIGHT = 0.075, 0.180
EYES = 0.150                           # height of the strap eyes above the bottom


def wall():
    """The side, in many rows so that it can be dented, between two rolled edges."""
    rolled = [(RADIUS - 0.001, 0.0), (RADIUS + 0.0018, 0.0008), (RADIUS + 0.0022, 0.0028), (RADIUS + 0.0014, 0.0046)]
    side = [(RADIUS, z) for z in steps(0.0056, HEIGHT - 0.018, 22)]
    return [(0, 0.004), (RADIUS - 0.004, 0.004), *rolled, *side, (RADIUS, HEIGHT - 0.012)]


LID = [(RADIUS + 0.0004, HEIGHT - 0.0165), (RADIUS + 0.0022, HEIGHT - 0.0160), (RADIUS + 0.0022, HEIGHT - 0.003),
       (RADIUS + 0.0010, HEIGHT - 0.0008), (RADIUS - 0.0015, HEIGHT), (RADIUS - 0.004, HEIGHT - 0.0008),
       (RADIUS - 0.006, HEIGHT - 0.003), (0.045, HEIGHT - 0.0022), (0.043, HEIGHT - 0.0008), (0.040, HEIGHT - 0.0004),
       (0.020, HEIGHT + 0.0004), (0, HEIGHT + 0.0006)]


def seam(bm):
    """Where the sheet was folded together, down the back."""
    rod(bm, [(0, RADIUS + 0.0002, z) for z in steps(0.005, HEIGHT - 0.014, 12)], 0.0013, 0, sides=10)


def lid_ring(bm):
    """A wire ring lying on the lid, held by a small strap of tin."""
    points = [(0.014 * math.cos(a), 0.014 * math.sin(a) - 0.010, HEIGHT + 0.0018 + 0.003 * (1 - math.sin(a)) / 2)
              for a in steps(0, 2 * math.pi, 21)[:-1]]
    rod(bm, points, 0.0011, 0, closed=True)
    rod(bm, [(-0.007, 0.0035, HEIGHT - 0.0005), (-0.004, 0.0035, HEIGHT + 0.0030), (0.004, 0.0035, HEIGHT + 0.0030),
             (0.007, 0.0035, HEIGHT - 0.0005)], 0.0016, 0)


def eye(bm, side):
    """A soldered patch with a wire eye for the strap."""
    before = len(bm.verts)
    patch = [(-0.013, -0.016), (0.013, -0.016), (0.013, 0.010), (0.008, 0.015), (-0.008, 0.015), (-0.013, 0.010)]
    plate(bm, patch, 0.0016, 0, 0.0004)
    for v in list(bm.verts)[before:]:                                          # bend it round the can
        a, out = v.co.x / RADIUS, RADIUS + 0.0004 - v.co.y
        v.co = (side * out * math.cos(a), side * out * math.sin(a), v.co.z + EYES - 0.006)
    x = side * (RADIUS + 0.0058)
    loop = [(x + side * 0.0062 * math.cos(a), 0.014 * math.sin(a), EYES + 0.0004 * side) for a in steps(0, 2 * math.pi, 21)[:-1]]
    rod(bm, loop, 0.0014, 0, closed=True)


def build(col, mats, name):
    bm = new_bmesh()
    lathe(bm, wall(), 0, segments=64)
    seam(bm)
    for centre, radius, depth in (((0.045, -0.060, 0.055), 0.034, 0.0045), ((-0.060, -0.045, 0.100), 0.028, 0.0030),
                                  ((-0.020, 0.072, 0.040), 0.030, 0.0035), ((0.070, 0.030, 0.090), 0.022, 0.0025)):
        dent(bm, centre, radius, depth)
    lathe(bm, LID, 0, segments=64)
    lid_ring(bm)
    for side in (-1, 1):
        eye(bm, side)
    return finish(bm, f"SM_{name}", col, [mats[s] for s in SLOTS], lift=-EYES)