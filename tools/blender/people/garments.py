"""Whole garments that more than one person wears: trousers, a jacket sleeve.

Each person passes their own sizes. seed changes where the folds fall, so two
people never have the same creases.
"""
import math

from mathutils import Vector

from shapes.cloth import creases, crumple
from shapes.curves import blend, bump, smooth_path, steps
from shapes.flesh import limb, melt, open_end
from shapes.mesh import grid, new_bmesh
from shapes.solid import rod

FULL = 2 * math.pi


def trousers(top, path, leg, seat=(0.79, 1.02), split=0.90, seed=0.0):
    """Loose, heavy, never pressed: creases fan out at the hips, behind the knees and at the hem.

    Seat and legs are melted into one piece, so nothing shows where they meet. The legs are open at the hem.
    top: the Wrap round the seat. path: the middle of the left leg, hip to hem.
    leg: {share of the way down: radius}. seat: from where to where the top goes.
    split: below this height the seat closes between the legs.
    """
    bm, wool = new_bmesh(), 0
    rows = [[top.at(a, z, -0.40 * max(0.0, split - z)) for a in steps(0, FULL, 49)[:-1]]
            for z in steps(*seat, 11)]
    rows = [[sum(rows[0], Vector()) / 48] * 48, *rows, [sum(rows[-1], Vector()) / 48] * 48]
    grid(bm, rows, wool, closed=True)
    legs = [smooth_path([(side * x, y, z) for x, y, z in path], 15) for side in (1, -1)]
    for side, middle in zip((1, -1), legs):

        def width(t):
            r = blend(leg, t)
            return r * 0.97, r * 1.05

        def folds(t, a, side=side):
            around = (math.cos(a), math.sin(a))
            inner = 0.5 - 0.5 * math.sin(a) * side                            # 1 on the inside of the leg
            stray = crumple((*around, t * 5.0 + side * 9 + seed), 0.8, 5.0)              # so no two folds run alike
            hip = 0.0050 * bump(t, 0.13, 0.10) * math.sin(t * 80 + 2.6 * a * side + stray) * (0.4 + 0.6 * inner)
            knee = 0.0048 * bump(t, 0.52, 0.08) * math.sin(t * 100 + 2.5 * math.cos(a) + stray) * (0.75 - 0.25 * math.cos(a))
            stack = 0.0062 * bump(t, 0.89, 0.075) * math.sin(t * 95 + 1.8 * math.cos(a + side) + stray) * (0.75 + 0.25 * math.cos(a))
            worn = creases((around[0], around[1], t * 3.5 + side * 5 + seed), 0.42, 0.0075)
            return hip + knee + stack + worn + crumple((*around, t * 6 + side * 3 + seed), 0.6, 0.010)
        limb(bm, middle, width, wool, (0, -1, 0), sides=32, folds=folds, cap=True)
    made = melt(bm, voxel=0.0055, smooth=3, faces=14000)
    for middle in legs:
        open_end(made, middle)
    return made


def sleeve(bm, arm, tweed, linen, horn, side, radius, seed=0.0, buttons=(0.022, 0.040, 0.058), longer=0.0):
    """Jacket sleeve with the shirt cuff showing. Lots of folds: sleeves get clutched and hang close to the camera.

    arm: shoulder, elbow, wrist. radius: {share of the way to the hem: radius}.
    buttons: how far above the wrist each one sits. longer: metres past the wrist, then the cuff is hidden.
    """
    shoulder, elbow, wrist = (Vector(p) for p in arm)
    down = (wrist - elbow).normalized()
    hem = wrist + down * longer
    path = smooth_path([(side * 0.110, 0.0, shoulder.z + 0.010), shoulder, shoulder.lerp(elbow, 0.5), elbow,
                        elbow.lerp(hem, 0.5), hem], 13)

    def width(t):
        r = blend(radius, t)
        return r * 0.95, r * 1.06

    def folds(t, a):
        around = (math.cos(a), math.sin(a))
        free = min(1.0, max(0.0, (t - 0.12) / 0.12)) * min(1.0, (1.0 - t) / 0.05)   # calm at the seam and the hem
        inner = 0.60 + 0.40 * around[0]                                       # the bend creases at the front
        stray = crumple((*around, t * 4.0 + side * 9 + seed), 0.8, 4.5)
        elbow_folds = 0.0066 * bump(t, 0.57, 0.10) * math.sin(t * 90 + 2.4 * math.sin(a) + stray) * inner
        slack = 0.0055 * bump(t, 0.85, 0.09) * math.sin(t * 85 + 2.0 * math.cos(a + 1.0) + stray)
        upper = 0.0035 * bump(t, 0.33, 0.09) * math.sin(t * 70 + 2.8 * math.cos(a + 0.5) + stray)
        worn = creases((*around, t * 4.0 + side * 5 + seed), 0.45, 0.006)
        return (elbow_folds + slack + upper + worn) * free + crumple((*around, t * 6 + side * 5 + seed), 0.6, 0.006)
    front = (0, -1, 0)
    limb(bm, path, width, tweed, front, sides=32, folds=folds, thickness=0.004)
    if not longer:
        limb(bm, [wrist - down * d for d in (0.050, 0.010, -0.010)], lambda t: (0.036, 0.040), linen, front,
             sides=24, thickness=0.002)                                       # shirt cuff
    outward = down.cross(Vector(front)).normalized()
    outward = outward if outward.x * side > 0 else -outward
    wide = blend(radius, 1.0)
    out = max(0.040, 0.95 * wide * math.sqrt(1 - (0.030 / (1.06 * wide)) ** 2) + 0.0035)    # onto the cloth, wide sleeves too
    for d in buttons:
        spot = wrist - down * d + outward * out + Vector((0, 0.030, 0))
        rod(bm, [spot, spot + outward * 0.0075], 0.0065, horn, sides=12)