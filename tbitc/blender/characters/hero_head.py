"""The numbers of the hero's head, neck and hair. How they are made: tools\\blender\\people\\head.py."""
from people import head
from shapes.curves import steps

HEAD = [                               # (centre, radii): balls that melt into one head
    ((0, 0.012, 1.690), (0.076, 0.097, 0.090)),       # skull; its top is his height, 1.78 m
    ((0, -0.030, 1.628), (0.060, 0.064, 0.080)),      # face
    ((0, -0.076, 1.683), (0.050, 0.022, 0.013)),      # brow
    ((0.047, 0.018, 1.612), (0.013, 0.027, 0.040)), ((-0.047, 0.018, 1.612), (0.013, 0.027, 0.040)),  # bone behind the ears
    ((0, -0.086, 1.602), (0.021, 0.009, 0.006)), ((0, -0.083, 1.592), (0.018, 0.009, 0.006)),      # lips
]
JAW = [                                # the same, under one tight skin: flat from the chin to the ears
    ((0, -0.068, 1.566), (0.026, 0.021, 0.020)),      # chin
    ((0, -0.066, 1.586), (0.031, 0.022, 0.020)),      # from the chin up to the lips
    ((0.019, -0.050, 1.572), 0.024), ((-0.019, -0.050, 1.572), 0.024),      # jaw
    ((0.032, -0.050, 1.641), 0.028), ((-0.032, -0.050, 1.641), 0.028),      # cheekbones
    ((0.030, -0.024, 1.590), 0.030), ((-0.030, -0.024, 1.590), 0.030),      # jaw corners
]
EARS = (0.0715, 0.008, 1.648), 1.0         # his left one: place, size
NOSE = [((0, -0.090, 1.672), 0.007), ((0, -0.103, 1.650), 0.009), ((0, -0.112, 1.630), 0.012), ((0, -0.098, 1.620), 0.010)]
# The neck runs up inside the skull, so there is no groove under it.
NECK = [((0, -0.004, 1.340), 0.084), ((0, 0.010, 1.440), 0.072), ((0, 0.016, 1.500), 0.0575), ((0, 0.014, 1.530), 0.056),
        ((0, 0.010, 1.600), 0.057), ((0, 0.010, 1.655), 0.060)]
# Head and neck part here, inside the shirt collar. Between 1.48 and 1.52 only the neck bone moves
# the skin (weights.py), so both sides of the cut always move together.
CUT = 1.500
BENDS = steps(1.510, 1.590, 9)
HAIR = {1.575: (0.056, 0.050, 0.060), 1.605: (0.068, 0.075, 0.084), 1.650: (0.079, 0.095, 0.110),
        1.690: (0.081, 0.100, 0.114), 1.735: (0.071, 0.086, 0.105), 1.765: (0.054, 0.062, 0.083),
        1.782: (0.030, 0.034, 0.050), 1.790: (0.002, 0.002, 0.002)}
# Lower edge by angle from the front: short sideburn, over the ear, down behind it, nape.
HAIR_EDGE = {76: 1.655, 86: 1.668, 100: 1.676, 112: 1.640, 125: 1.606, 145: 1.588, 180: 1.580}


def head_and_neck():
    return head.head_and_neck(HEAD, JAW, NOSE, NECK, CUT, BENDS, EARS)


def hair(bm, slot):
    head.short_hair(bm, slot, HAIR, HAIR_EDGE)