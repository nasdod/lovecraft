"""A six-shot double-action revolver of about 1902, 4 inch barrel, 24 cm long.

The common American type of that time. No maker's name or badge on purpose.
The muzzle looks along +X, the sights are up, and the origin is in the middle of
the grip, where the hand closes. One mesh: in the story nobody fires it.

The outlines were traced from a photograph, so they are in its pixels
(x to the right, y down) and at() turns them into metres.
"""
import math

from mathutils import Matrix, Vector

from shapes.curves import blend, steps
from shapes.mesh import finish, grid, new_bmesh
from shapes.plate import plate
from shapes.solid import lathe

SLOTS = {
    "M_Revolver_Nickel": (0.60, 0.58, 0.55, 1.0),
    "M_Revolver_Steel": (0.18, 0.16, 0.15, 1.0),         # hammer and trigger
    "M_Revolver_Grip": (0.02, 0.02, 0.02, 1.0),          # black hard rubber
}
NICKEL, STEEL, GRIP = 0, 1, 2

PIXEL = 0.0002484                      # metres: the 4 inch barrel is 409 pixels long
HAND = (105, 400)                      # the origin on the photograph
BORE, AXLE = 81, 134                   # heights of the barrel's and the cylinder's middle
WIDE = 0.0140                          # thickness of the frame

FRAME = [(316, 52), (322, 42), (332, 36), (345, 33), (572, 33), (585, 39), (600, 41), (620, 41), (625, 47),
         (625, 145), (619, 158), (610, 168), (603, 185), (599, 203), (598, 268), (560, 270), (540, 273), (526, 280),
         (505, 288), (490, 270), (470, 262), (430, 259), (395, 261), (365, 270), (340, 285), (325, 302), (310, 312),
         (300, 306), (290, 296), (275, 289), (255, 285), (235, 287), (215, 295), (202, 310), (188, 340), (177, 375),
         (170, 410), (166, 450), (163, 490), (161, 530), (156, 546), (145, 553), (100, 556), (60, 556), (43, 546),
         (32, 520), (27, 480), (30, 440), (40, 402), (60, 358), (85, 313), (105, 278), (126, 246), (136, 222),
         (140, 200), (139, 180), (137, 165), (141, 155), (155, 149), (198, 142), (230, 137), (260, 124), (285, 108),
         (300, 90), (310, 70)]
WINDOW = [(363, 58), (550, 58), (550, 210), (363, 210)]
GUARD = [(526, 270), (516, 290), (512, 310), (510, 330), (505, 350), (492, 370), (470, 385), (440, 398), (410, 404),
         (380, 406), (355, 403), (335, 393), (322, 375), (314, 350), (308, 325), (300, 300), (325, 292),
         (321, 312), (322, 330), (326, 355), (340, 380), (362, 395), (390, 397), (420, 393), (450, 383), (476, 368),
         (493, 350), (500, 330), (501, 305), (495, 280)]
HAMMER = [(221, 45), (224, 41), (232, 39), (243, 41), (255, 47), (268, 54), (278, 57), (290, 56), (296, 51), (306, 53),
          (320, 62), (320, 110), (260, 145), (196, 150), (200, 136), (215, 118), (240, 106), (270, 101), (268, 88),
          (260, 75), (250, 64), (238, 53), (228, 49)]
TRIGGER = [(350, 280), (365, 255), (425, 255), (428, 268), (424, 280), (412, 297), (405, 312), (403, 330), (406, 345),
           (415, 360), (430, 372), (454, 378), (452, 381), (430, 380), (410, 372), (395, 357), (386, 335), (384, 312),
           (384, 296), (370, 291)]
LUG = [(782, 100), (875, 100), (866, 109), (855, 113), (845, 120), (838, 130), (832, 140), (829, 147), (782, 147)]
SIGHT_BASE = [(870, 60), (874, 51), (878, 45), (950, 45), (956, 52), (960, 60)]
SIGHT = [(877, 50), (877, 45), (880, 36), (888, 26), (900, 19), (913, 17), (928, 20), (942, 30), (950, 42), (952, 50)]

# (along, radius) in pixels, back to front
BARREL = [(600, 0), (600, 35), (628, 35), (634, 33), (662, 31), (870, 29.5), (962, 28.5), (970, 26), (974, 22),
          (974, 19), (972, 18), (930, 18), (930, 0)]
SHANK = [(565, 0), (565, 38), (567, 40), (621, 40), (625, 37), (625, 0)]                # frame round the barrel
YOKE = [(560, 0), (560, 26), (622, 26), (625, 23), (625, 0)]                            # and round the ejector
SHIELD = [(312, 0), (312, 36), (322, 52), (335, 63), (350, 70), (361, 72), (361, 0)]    # behind the cylinder
EJECTOR = [(600, 0), (600, 12.5), (742, 12.5), (742, 14), (759, 14), (760, 18), (762, 19.5), (775, 19.5), (777, 18),
           (777, 14), (783, 14), (783, 0)]
PIN = [(830, 0), (830, 5.5), (840, 5.5), (843, 3), (843, 0)]
SCREWS = ((161, 198, 7), (335, 76, 10), (467, 236, 9), (316, 284, 8))                   # right side: x, y, radius

DRUM = (365, 548)                      # the cylinder: its two ends
DRUM_RADIUS, FLUTE_DEPTH, FLUTE_WIDTH, FLUTE_BACK = 74.0, 13.0, math.radians(17), 424

# the grip: height on the photograph -> (back edge, front edge)
GRIP_SIDES = {248: (129, 174), 262: (119, 195), 281: (109, 200), 303: (96, 197), 322: (85, 191), 345: (72, 181),
              375: (57, 173), 410: (42, 166), 450: (34, 162), 490: (33, 159), 520: (37, 157), 545: (48, 152), 556: (67, 136)}
BADGE = (166, 281, 35)
GRIP_SCREW = (97, 430, 13)


def at(x, y):
    """Photograph -> (x, z) in metres."""
    return (x - HAND[0]) * PIXEL, (HAND[1] - y) * PIXEL


def cut(bm, outline, thickness, slot, bevel=0.0005, y=0.0, holes=(), corner=50.0, rounded=False):
    return plate(bm, [at(*p) for p in outline], thickness, slot, bevel, y, [[at(*p) for p in h] for h in holes],
                 corner, rounded)


def turned(bm, profile, slot, height, segments=32):
    """A lathe part that lies along X at this height of the photograph."""
    before = len(bm.verts)
    lathe(bm, [(r * PIXEL, x * PIXEL) for x, r in profile], slot, segments)
    dx, dz = at(0, height)
    lie_down = Matrix.Translation((dx, 0, dz)) @ Matrix.Rotation(math.pi / 2, 4, "Y")
    for v in list(bm.verts)[before:]:
        v.co = lie_down @ v.co


def button(bm, x, y, radius, start, height, slot, side, oval=1.0):
    """A round, slightly domed head on the side of the gun. side: -1 = right, 1 = left."""
    before = len(bm.verts)
    r, h = radius * PIXEL, height
    lathe(bm, [(0, -0.005), (r, -0.005), (r, h * 0.6), (r * 0.88, h), (0, h * 1.15)], slot, 24)
    px, pz = at(x, y)
    turn = Matrix.Rotation(-side * math.pi / 2, 4, "X")
    for v in list(bm.verts)[before:]:
        v.co.x *= oval
        v.co = turn @ v.co + Vector((px, side * start, pz))


def screw(bm, x, y, radius, start, side):
    """Two half-moons with the slot between them."""
    for half in (0, math.pi):
        arc = [half + 0.35 + a for a in steps(0.0, math.pi - 0.70, 9)]
        tilt = 0.9 + x * 0.01                                                  # every slot stops somewhere else
        cut(bm, [(x + radius * math.cos(a + tilt), y + radius * math.sin(a + tilt)) for a in arc],
            0.0016, NICKEL, 0.0002, side * start, corner=40)


def drum_radius(angle, x):
    """The cylinder with its six flutes, which end in a round tip towards the back."""
    near = (angle + math.pi / 6) % (math.pi / 3) - math.pi / 6                 # angle from the nearest flute
    tip = min(max((x - FLUTE_BACK) / 26, 0.0), 1.0)
    width = FLUTE_WIDTH * math.sqrt(1 - (1 - tip) ** 2)
    if width < 0.01 or abs(near) >= width:
        return DRUM_RADIUS
    return DRUM_RADIUS - FLUTE_DEPTH * (width / FLUTE_WIDTH) * (1 - (near / width) ** 2)


def drum(bm):
    """The cylinder: fluted outside, six loaded chambers in front."""
    count = 96
    xs = [DRUM[0], DRUM[0] + 3, 385, 405, 420, 426, 430, 436, 443, 451, 470, 510, 535, DRUM[1] - 3, DRUM[1]]
    rows = []
    for x in xs:
        shrink = 3 if x in DRUM else 0
        rows.append([Vector((*at(x, AXLE), 0)).xzy + Vector((0, r * math.cos(a), r * math.sin(a))) * PIXEL
                     for a in (2 * math.pi * i / count for i in range(count))
                     for r in (drum_radius(a, x) - shrink,)])
    grid(bm, rows, NICKEL, closed=True)
    turned(bm, [(DRUM[0], 0), (DRUM[0], DRUM_RADIUS - 3)], NICKEL, AXLE, count)
    before = len(bm.verts)
    face = [(math.cos(a) * r, math.sin(a) * r) for a in (2 * math.pi * i / count for i in range(count))
            for r in ((drum_radius(a, DRUM[1]) - 3) * PIXEL,)]
    holes, bullets = [], []
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        middle = Vector((math.cos(a), math.sin(a))) * (AXLE - BORE) * PIXEL
        bullets.append(middle)
        holes.append([middle + Vector((math.cos(b), math.sin(b))) * 18 * PIXEL for b in steps(0, 2 * math.pi, 17)[:-1]])
    plate(bm, face, 0.004, NICKEL, 0.0001, 0.0, holes, corner=80)
    for middle in bullets:
        start = len(bm.verts)
        lathe(bm, [(0.0047, 0.0), (0.0044, -0.0004), (0.0035, 0.0006), (0.0018, 0.0014), (0, 0.0017)], STEEL, 16)
        for v in list(bm.verts)[start:]:
            v.co = Vector((middle.x + v.co.x, 0.0010 - v.co.z, middle.y + v.co.y))
    dx, dz = at(DRUM[1], AXLE)
    for v in list(bm.verts)[before:]:                                          # the front plate was drawn in XZ
        v.co = Vector((dx - 0.0020 - v.co.y, v.co.x, v.co.z + dz))


def grip_height(u, v):
    """How far the grip stands out from the middle of the gun, u across and v down, both 0 to 1."""
    across = max(1 - abs(2 * u - 1) ** 2.4, 0.0) ** 0.5
    down = blend({0.0: 0.35, 0.10: 0.45, 0.30: 0.80, 0.60: 1.0, 1.0: 0.95}, v)
    end = min(1.0, v / 0.03, (1 - v) / 0.03)
    return WIDE / 2 - 0.0012 + 0.0092 * across * down * math.sqrt(max(end, 0.0))


def rough(x, y, u, v):
    """Is this part of the grip cut into small points? Not at the edges, the badge or the diamond."""
    diamond = abs(x - GRIP_SCREW[0]) / 21 + abs(y - GRIP_SCREW[1]) / 50 < 1
    badge = math.dist((x, y), BADGE[:2]) < BADGE[2] + 12
    return 0.09 < u < 0.91 and 0.13 < v < 0.93 and not diamond and not badge


def grip(bm, side):
    top, bottom = min(GRIP_SIDES), max(GRIP_SIDES)
    us = [0.0, 0.015, 0.05, *steps(0.09, 0.91, 29), 0.95, 0.985, 1.0]
    vs = [0.0, 0.008, 0.03, *steps(0.05, 0.95, 61), 0.97, 0.992, 1.0]
    rows = []
    for j, v in enumerate(vs):
        y = bottom + (top - bottom) * (1 - v)
        back, front = blend(GRIP_SIDES, y)
        row = []
        for i, u in enumerate(us):
            x = back + (front - back) * u
            out = grip_height(u, v)
            if rough(x, y, u, v):
                out += 0.0007 * (i % 2) * (j % 2)                              # a small pyramid every second point
            if math.dist((x, y), BADGE[:2]) < BADGE[2] + 5:
                out = min(out, WIDE / 2 + 0.0026)                              # a flat seat for the badge
            px, pz = at(x, y)
            row.append(Vector((px, side * out, pz)))
        rows.append(row)
    if side < 0:
        rows = rows[::-1]
    grid(bm, rows, GRIP)
    x, y, r = BADGE
    button(bm, x, y, r, WIDE / 2 + 0.0026, 0.0008, GRIP, side)
    x, y, r = GRIP_SCREW
    button(bm, x, y, r, WIDE / 2 + 0.0078, 0.0008, NICKEL, side)


def build(col, mats, name):
    bm = new_bmesh()
    cut(bm, FRAME, WIDE, NICKEL, 0.0016, holes=[WINDOW])
    cut(bm, GUARD, 0.0100, NICKEL, 0.0007, rounded=True)
    cut(bm, HAMMER, 0.0066, STEEL, 0.0004, rounded=True)
    cut(bm, TRIGGER, 0.0074, STEEL, 0.0005, rounded=True)
    for profile, height in ((BARREL, BORE), (SHANK, BORE), (YOKE, AXLE), (SHIELD, AXLE), (EJECTOR, AXLE), (PIN, AXLE)):
        turned(bm, profile, NICKEL, height, 40)
    cut(bm, LUG, 0.0076, NICKEL, 0.0014, rounded=True)
    cut(bm, SIGHT_BASE, 0.0058, NICKEL, 0.0010)
    cut(bm, SIGHT, 0.0026, NICKEL, 0.0005)
    drum(bm)
    for x, y, r in SCREWS:
        screw(bm, x, y, r, WIDE / 2, -1)
    button(bm, 284, 166, 15, WIDE / 2, 0.0034, NICKEL, 1, oval=1.5)            # the latch that lets the cylinder out
    for side in (-1, 1):
        grip(bm, side)
    return finish(bm, f"SM_{name}", col, [mats[s] for s in SLOTS])