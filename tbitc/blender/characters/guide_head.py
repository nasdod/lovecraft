"""The numbers of the guide's head, neck and hair. How they are made: tools\\blender\\people\\head.py.

A lean older man: narrower face, longer jaw, bigger ears and nose than the hero.
"""
from people import head
from shapes.curves import steps

HEAD = [                               # (centre, radii): balls that melt into one head
    ((0, 0.012, 1.656), (0.075, 0.096, 0.089)),       # skull; its top is his height, 1.745 m
    ((0, -0.030, 1.592), (0.056, 0.063, 0.082)),      # face
    ((0, -0.077, 1.649), (0.050, 0.023, 0.014)),      # brow
    ((0.046, 0.018, 1.580), (0.014, 0.024, 0.036)), ((-0.046, 0.018, 1.580), (0.014, 0.024, 0.036)),  # bone behind the ears
    ((0, -0.086, 1.565), (0.022, 0.009, 0.006)), ((0, -0.083, 1.555), (0.019, 0.009, 0.006)),      # lips
    ((0, -0.006, 1.350), (0.100, 0.076, 0.100)),      # chest, seen in the open collar
]
JAW = [                                # the same, under one tight skin: flat from the chin to the ears
    ((0, -0.069, 1.526), (0.024, 0.021, 0.021)),      # chin
    ((0, -0.066, 1.548), (0.030, 0.022, 0.020)),      # from the chin up to the lips
    ((0.018, -0.050, 1.533), 0.024), ((-0.018, -0.050, 1.533), 0.024),      # jaw
    ((0.032, -0.048, 1.608), 0.028), ((-0.032, -0.048, 1.608), 0.028),      # cheekbones
    ((0.030, -0.022, 1.552), 0.028), ((-0.030, -0.022, 1.552), 0.028),      # jaw corners
]
EARS = (0.0690, 0.008, 1.612), 1.06        # his left one: place, size
NOSE = [((0, -0.090, 1.640), 0.007), ((0, -0.107, 1.614), 0.010), ((0, -0.116, 1.592), 0.012), ((0, -0.098, 1.582), 0.010)]
NECK = [((0, -0.004, 1.310), 0.080), ((0, 0.010, 1.412), 0.068), ((0, 0.018, 1.470), 0.0550), ((0, 0.015, 1.498), 0.0535),
        ((0, 0.010, 1.566), 0.055), ((0, 0.010, 1.621), 0.058)]
CUT = 1.470                            # inside the collar, where only the neck bone moves the skin
BENDS = steps(1.480, 1.556, 9)
HAIR = {1.541: (0.055, 0.050, 0.060), 1.571: (0.067, 0.075, 0.084), 1.616: (0.077, 0.094, 0.109),
        1.656: (0.079, 0.099, 0.113), 1.701: (0.070, 0.085, 0.104), 1.731: (0.053, 0.061, 0.082),
        1.748: (0.030, 0.034, 0.050), 1.755: (0.002, 0.002, 0.002)}
# Lower edge by angle from the front: longer sideburns than the hero's, the nape uncut for a while.
HAIR_EDGE = {74: 1.600, 82: 1.612, 90: 1.642, 100: 1.646, 112: 1.612, 125: 1.572, 145: 1.552, 180: 1.546}


def head_and_neck():
    return head.head_and_neck(HEAD, JAW, NOSE, NECK, CUT, BENDS, EARS)


def hair(bm, slot):
    head.short_hair(bm, slot, HAIR, HAIR_EDGE, start=74, thickness=0.008)