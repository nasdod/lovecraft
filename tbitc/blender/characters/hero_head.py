"""The hero's head, neck and hair. Hands are shared: tools\\blender\\people\\hand.py.

His face is never shown in the game, so the head has the right outline (brow,
nose, jaw, ears) but no eyes.
"""
import math

from shapes.cloth import Wrap, cloth
from shapes.curves import blend, steps
from shapes.flesh import add_rows, ball, close_top, melt, split
from shapes.mesh import new_bmesh
from shapes.solid import rod

HEAD = [                               # (centre, radii): balls that melt into one head
    ((0, 0.012, 1.690), (0.076, 0.097, 0.090)),       # skull; its top is his height, 1.78 m
    ((0, -0.030, 1.628), (0.060, 0.064, 0.080)),      # face
    ((0, -0.070, 1.563), (0.024, 0.021, 0.018)),      # chin
    ((0, -0.076, 1.683), (0.050, 0.022, 0.013)),      # brow
    ((0.034, -0.054, 1.642), 0.027), ((-0.034, -0.054, 1.642), 0.027),      # cheekbones
    ((0.030, -0.024, 1.590), 0.030), ((-0.030, -0.024, 1.590), 0.030),      # jaw corners
    ((0.047, 0.018, 1.612), (0.018, 0.024, 0.034)), ((-0.047, 0.018, 1.612), (0.018, 0.024, 0.034)),  # bone behind the ears
    ((0, -0.090, 1.597), (0.021, 0.009, 0.010)),      # mouth
    ((0.078, 0.012, 1.647), (0.009, 0.018, 0.031)), ((-0.078, 0.012, 1.647), (0.009, 0.018, 0.031)),  # ears
]
NECK = [(0, -0.004, 1.340), (0, 0.010, 1.440), (0, 0.016, 1.500), (0, 0.014, 1.530), (0, 0.010, 1.600),
        (0, 0.010, 1.655)]                                                  # runs up inside the skull: no groove under it
NECK_WIDTH = [0.084, 0.072, 0.0575, 0.056, 0.057, 0.060]
# Head and neck part here, inside the shirt collar. Between 1.48 and 1.52 only the neck bone moves
# the skin (weights.py), so both sides of the cut always move together.
CUT = 1.500
BENDS = steps(1.510, 1.590, 9)     
HAIR = {1.575: (0.056, 0.050, 0.060), 1.605: (0.068, 0.075, 0.084), 1.650: (0.079, 0.095, 0.110),
        1.690: (0.081, 0.100, 0.114), 1.735: (0.071, 0.086, 0.105), 1.765: (0.054, 0.062, 0.083),
        1.782: (0.030, 0.034, 0.050), 1.790: (0.002, 0.002, 0.002)}


def head_and_neck():
    """One skin from the crown down into the shirt, cut level at CUT: (head, neck).

    The neck belongs to the body and is closed on top, so nothing is hollow under
    the collar when the head is hidden from the first-person camera.
    """
    bm = new_bmesh()
    for centre, radii in HEAD:
        ball(bm, centre, radii)
    rod(bm, [(0, -0.090, 1.672), (0, -0.103, 1.650), (0, -0.112, 1.630), (0, -0.098, 1.620)],
        [0.007, 0.009, 0.012, 0.010], 0)                                    # nose
    rod(bm, NECK, NECK_WIDTH, 0, sides=24)
    skin = melt(bm, voxel=0.004, smooth=12, faces=5000)
    add_rows(skin, BENDS)
    head, neck = split(skin, CUT)
    close_top(neck, CUT)
    return head, neck

def hair(bm, slot):
    """Short hair: temples, sides behind the ears, nape, and the crown for when the hat is off."""
    wrap = Wrap(HAIR, square=2.0)
    start = math.radians(76)
    # Lower edge by angle from the front: short sideburn, over the ear, down behind it, nape.
    edge = {76: 1.655, 86: 1.668, 100: 1.676, 112: 1.640, 125: 1.606, 145: 1.588, 180: 1.580}

    def lower(a):
        return blend(edge, 180 - abs(math.degrees(a) - 180))
    angles = steps(start, 2 * math.pi - start, 48)
    cloth(bm, [[wrap.at(a, lower(a) + (1.745 - lower(a)) * t, 0.002 * math.sin(a * 41 + t * 5) * (1 - t))
                for a in angles] for t in steps(0.0, 1.0, 9)], slot, 0.006)
    # The crown: closed all round, combed back from a hairline high on the forehead.
    full = steps(0.0, 2 * math.pi, 49)[:-1]
    cloth(bm, [[wrap.at(a, z + 0.016 * (0.5 + 0.5 * math.cos(a)) * (1.790 - z) / 0.060, 0.0015 * math.sin(a * 24 + z * 90))
                for a in full] for z in (1.730, 1.742, 1.754, 1.765, 1.775, 1.782, 1.787, 1.790)], slot, 0.004, closed=True)