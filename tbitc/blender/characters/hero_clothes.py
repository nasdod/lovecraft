"""The hero's clothes: plain, worn country dress of about 1905.

After the photo of Mammoth Cave guides Ars chose (the man on the left): soft
wide-brimmed hat, open jacket, buttoned waistcoat, shirt open at the neck,
loose trousers. No tie, no overcoat. Every function adds one garment to an open
bmesh. Layers share one body table: shirt < waistcoat < jacket. What other people
wear too is in tools\\blender\\people: tailor.py (pieces) and garments.py.
"""
import math

from mathutils import Matrix, Vector

from people import garments
from people.tailor import buttons, collar, heights, lapels, open_front
from people.work_boots import work_boots
from shapes.cloth import Wrap, cloth, creases, crumple, patch
from shapes.curves import blend, bump, steps
from shapes.solid import lathe

BACK = math.pi
FULL = 2 * math.pi

# {height: (half width, front depth, back depth)} of the jacket; the rest sits inside it
JACKET_BODY = {1.515: (0.070, 0.066, 0.076), 1.490: (0.090, 0.076, 0.086), 1.465: (0.136, 0.090, 0.097),
               1.440: (0.174, 0.104, 0.108), 1.400: (0.192, 0.121, 0.117), 1.300: (0.196, 0.138, 0.122),
               1.180: (0.188, 0.139, 0.115), 1.080: (0.184, 0.137, 0.114), 0.980: (0.191, 0.137, 0.127),
               0.850: (0.204, 0.142, 0.143), 0.740: (0.212, 0.148, 0.150)}
JACKET_HEM, VEST_HEM = 0.755, 0.955
VEST_IN, SHIRT_IN, TROUSERS_IN = -0.016, -0.024, -0.021   # how far inside the jacket each layer sits

# Half the front opening of each layer, radians at a height
JACKET_EDGE = {0.755: 0.74, 0.90: 0.56, 1.08: 0.46, 1.20: 0.47, 1.40: 0.58, 1.49: 0.86}
VEST_EDGE = {0.955: 0.07, 1.00: 0.0, 1.25: 0.0, 1.28: 0.06, 1.42: 0.33, 1.49: 0.62}
SHIRT_EDGE = {1.20: 0.0, 1.385: 0.0, 1.41: 0.05, 1.505: 0.42}
# Trousers: middle of the left leg, hip to hem, and its radius on the way
LEG_PATH = [(0.086, 0.002, 0.94), (0.094, -0.004, 0.72), (0.099, -0.012, 0.50), (0.102, 0.006, 0.28),
            (0.103, 0.036, 0.165), (0.104, 0.010, 0.098)]              # the hem rises at the front, over the boot
LEG = {0.0: 0.074, 0.06: 0.088, 0.16: 0.096, 0.35: 0.087, 0.55: 0.079, 0.80: 0.078, 1.0: 0.083}
# Sleeve radius along the arm: a natural shoulder, then straight down to the cuff
SLEEVE = {0.0: 0.034, 0.06: 0.050, 0.16: 0.062, 0.36: 0.058, 0.60: 0.053, 1.0: 0.050}


def jacket_folds(a, z):
    """Soft old tweed: it sags over the pockets, pulls at the waist, flares a little at the hem."""
    around = (math.cos(a), math.sin(a))
    drop = max(0.0, (1.06 - z) / 0.30)
    hem = 0.007 * drop * (math.cos(6 * a + 0.8) + 0.5 * math.cos(11 * a - 1.0))
    vent = -0.012 * bump(a, BACK, 0.05) * min(1.0, drop)
    pulled = creases((around[0], around[1], z * 2.2 + 3.0), 0.30, 0.0065)
    return hem + vent + pulled + crumple((*around, z * 4.0), 0.5, 0.008)


def vest_folds(a, z):
    around = (math.cos(a) * 1.5, math.sin(a) * 1.5)
    return creases((*around, z * 5.0), 0.30, 0.003) * (1.0 - bump(a % FULL, 0.0, 0.10) - bump(a % FULL, FULL, 0.10))


def shirt_folds(a, z):
    return creases((a * 2.0, z * 3.0, 7.0), 0.30, 0.004)


JACKET = Wrap(JACKET_BODY, folds=jacket_folds)
VEST = Wrap(JACKET_BODY, VEST_IN, vest_folds)
SHIRT = Wrap(JACKET_BODY, SHIRT_IN, shirt_folds)


def jacket(bm, tweed, horn):
    def rounded(a):
        return 0.045 * bump(a, 0.70, 0.16) - 0.004 * math.sin(a * 3)           # front corners cut away
    fronts = open_front(bm, JACKET, JACKET_EDGE, tweed, JACKET_HEM, 1.508, 0.020, 97, 0.005, hem=rounded)
    lapels(bm, JACKET, fronts, tweed, 1.12, 1.455, 0.074, 0.009, 0.003)
    collar(bm, JACKET, tweed, 0.90, 1.504, 0.026, 0.050, 0.009, 0.003)
    for side in (1, -1):
        span = (1.00, 1.50) if side > 0 else (FULL - 1.50, FULL - 1.00)
        patch(bm, JACKET, tweed, span, (0.865, 0.925), 0.009, 0.004)          # pocket flaps
    # Men's jackets button left over right, so the buttons sit on his right side (-X).
    buttons(bm, JACKET, horn, [(FULL - blend(JACKET_EDGE, z) - 0.09, z) for z in (1.09, 0.99, 0.89)], 0.010, 0.003)


def waistcoat(bm, wool, horn):
    def pointed(a):
        return -0.034 * bump(a, 0.17, 0.12) + 0.012 * bump(a, 0.0, 0.05)       # two points at the front
    open_front(bm, VEST, VEST_EDGE, wool, VEST_HEM, 1.488, 0.024, 73, 0.003, hem=pointed)
    patch(bm, VEST, wool, (-0.07, 0.07), (VEST_HEM + 0.045, 1.255), -0.001, 0.002)  # overlap behind the buttons
    buttons(bm, VEST, horn, [(0.0, z) for z in (1.010, 1.056, 1.102, 1.148, 1.194, 1.240)], 0.0065, 0.003)
    for side in (1, -1):
        span = (0.30, 0.62) if side > 0 else (FULL - 0.62, FULL - 0.30)
        patch(bm, VEST, wool, span, (1.045, 1.062), 0.004, 0.002)             # pocket edges


def shirt(bm, linen, horn):
    rows = []
    for z in heights(1.20, 1.505, 0.022):
        gap = max(0.002, blend(SHIRT_EDGE, z))
        rows.append([SHIRT.at(a, z) for a in steps(gap, FULL - gap, 61)])
    cloth(bm, rows, linen, 0.002)
    patch(bm, SHIRT, linen, (-0.06, 0.06), (1.205, 1.365), -0.0012, 0.002)    # overlap behind the buttons
    collar(bm, SHIRT, linen, 0.46, 1.500, 0.030, 0.034, 0.014, 0.002, points=0.9)
    buttons(bm, SHIRT, horn, [(FULL - 0.03, 1.37), (FULL - 0.03, 1.31)], 0.0050, 0.003)


def trousers():
    seat = Wrap(JACKET_BODY, TROUSERS_IN, lambda a, z: creases((math.cos(a), math.sin(a), z * 3), 0.35, 0.004))
    return garments.trousers(seat, LEG_PATH, LEG)


def sleeve(bm, arm, tweed, linen, horn, side):
    garments.sleeve(bm, arm, tweed, linen, horn, side, SLEEVE)


def boots(bm, leather, sole):
    """The same make as the guide's, without nails and iron: his steps are quiet."""
    work_boots(bm, leather, sole, sole, sole, foot=(0.104, 0.004), turn_out=9.0, iron=False)


def soft_hat(bm, felt, ribbon):
    """Old felt hat: wide uneven brim dipping at the front, crown pinched along the top."""
    first = len(bm.verts)
    lathe(bm, [(0.090, -0.002), (0.112, -0.004), (0.138, -0.003), (0.163, -0.002), (0.165, 0.000), (0.163, 0.002),
               (0.138, 0.001), (0.112, 0.001), (0.098, 0.004), (0.094, 0.012), (0.093, 0.035), (0.090, 0.060),
               (0.085, 0.080), (0.077, 0.096), (0.064, 0.107), (0.046, 0.112), (0.024, 0.113), (0, 0.113)],
          felt, segments=64)
    lathe(bm, [(0.0955, 0.007), (0.0966, 0.009), (0.0955, 0.032), (0.0930, 0.033)], ribbon, segments=64)
    bm.verts.ensure_lookup_table()
    place = Matrix.Translation((0, 0.004, 1.704)) @ Matrix.Rotation(math.radians(6), 4, "X")
    for v in bm.verts[first:]:
        x, y, z = v.co
        r = math.hypot(x, y)
        if r > 0.097:                                                         # brim
            t = (r - 0.097) / 0.068
            v.co.z += t * (0.009 * (abs(x) / r) ** 2 - 0.020 * max(0.0, -y / r) ** 2 + 0.004 * max(0.0, y / r))
            v.co.z += t * crumple((x, y, 1.0), 0.09, 0.016)
        elif z > 0.034:                                                       # crown
            up = min(1.0, (z - 0.034) / 0.070)
            v.co.z -= 0.030 * up * bump(x, 0.0, 0.026) * bump(y, 0.010, 0.085)  # crease from front to back
            pinch = up * bump(y, -0.062, 0.035)                                # finger dents at the front
            v.co.x *= 1.0 - 0.34 * pinch
            v.co += Vector((x, y, 0)) * crumple((x, y, z), 0.05, 0.10) * up
        v.co = place @ Vector((v.co.x * 0.92, v.co.y * 1.12, v.co.z))