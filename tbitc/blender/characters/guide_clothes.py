"""The guide's clothes: a working man's, older and looser than the hero's.

After the photo of Mammoth Cave guides Ars chose (the man on the right): flat
cap, worn jacket hanging open, light shirt tucked into belted trousers, heavy
boots, a tin can on a strap. No waistcoat. Every function adds one garment to
an open bmesh. What the hero wears too is in tools\\blender\\people: tailor.py
(pieces) and garments.py.
"""
import math

from mathutils import Matrix, Vector

from people import garments
from people.tailor import buttons, collar, heights, lapels, open_front, taut_strap
from people.work_boots import work_boots
from shapes.cloth import Wrap, cloth, creases, crumple, patch
from shapes.curves import blend, bump, steps
from shapes.mesh import grid
from shapes.solid import rod

BACK = math.pi
FULL = 2 * math.pi

# {height: (half width, front depth, back depth)}
JACKET_BODY = {1.485: (0.070, 0.066, 0.076), 1.460: (0.090, 0.078, 0.087), 1.435: (0.134, 0.092, 0.098),
               1.410: (0.170, 0.106, 0.110), 1.372: (0.187, 0.124, 0.120), 1.275: (0.192, 0.142, 0.126),
               1.155: (0.189, 0.146, 0.122), 1.060: (0.190, 0.146, 0.122), 0.960: (0.198, 0.148, 0.134),
               0.830: (0.211, 0.153, 0.148), 0.720: (0.219, 0.158, 0.155)}
SHIRT_BODY = {1.485: (0.047, 0.043, 0.053), 1.460: (0.066, 0.053, 0.063), 1.435: (0.110, 0.067, 0.074),
              1.410: (0.146, 0.082, 0.086), 1.372: (0.163, 0.100, 0.096), 1.275: (0.167, 0.116, 0.101),
              1.155: (0.158, 0.116, 0.095), 1.060: (0.150, 0.113, 0.093), 1.010: (0.143, 0.105, 0.091),
              0.960: (0.141, 0.102, 0.090)}
SEAT = {1.030: (0.149, 0.111, 0.097), 0.960: (0.159, 0.114, 0.107), 0.900: (0.171, 0.113, 0.120),
        0.830: (0.180, 0.110, 0.122), 0.770: (0.183, 0.099, 0.116)}
JACKET_HEM = 0.735
BELT = 0.978, 1.012                    # lower and upper edge

# Half the front opening, radians at a height
JACKET_EDGE = {0.735: 0.98, 0.88: 0.84, 1.06: 0.72, 1.18: 0.66, 1.37: 0.64, 1.46: 0.88}
# On his right the jacket is pushed back behind the holster
HOLSTER_EDGE = {0.735: 1.34, 0.88: 1.46, 0.99: 1.42, 1.08: 1.02, 1.18: 0.68, 1.37: 0.64, 1.46: 0.88}
SHIRT_EDGE = {1.20: 0.0, 1.335: 0.0, 1.365: 0.10, 1.475: 0.46}
# Trousers: middle of the left leg, hip to hem, and its radius on the way
LEG_PATH = [(0.084, 0.002, 0.92), (0.097, -0.004, 0.705), (0.100, -0.012, 0.49), (0.100, 0.002, 0.275), (0.102, 0.036, 0.170), (0.103, 0.011, 0.108)]   # the hem rises at the front, over the boot
LEG = {0.0: 0.080, 0.06: 0.090, 0.16: 0.090, 0.35: 0.084, 0.55: 0.080, 0.80: 0.078, 1.0: 0.081}
SLEEVE = {0.0: 0.034, 0.06: 0.050, 0.16: 0.063, 0.36: 0.061, 0.60: 0.057, 1.0: 0.054}


def jacket_folds(a, z):
    """Old canvas that has been wet and dried many times: deeper creases than the hero's tweed."""
    around = (math.cos(a), math.sin(a))
    drop = max(0.0, (1.04 - z) / 0.30)
    hem = 0.009 * drop * (math.cos(5 * a + 2.1) + 0.5 * math.cos(9 * a - 0.4))
    pulled = creases((around[0] + 4.0, around[1], z * 2.4), 0.28, 0.0085)
    return hem + pulled + crumple((around[0], around[1] + 6.0, z * 4.0), 0.45, 0.011)


def shirt_folds(a, z):
    """Tucked in and pulled up again by work: it hangs over the belt in soft folds."""
    over = bump(z, 1.050, 0.040) * (0.011 + 0.006 * math.cos(9 * a + 1.0) + 0.004 * math.cos(16 * a))
    long = 0.0035 * bump(z, 1.13, 0.10) * math.cos(12 * a + 2.0 * math.sin(3 * a))
    return over + long + creases((math.cos(a) * 1.6, math.sin(a) * 1.6 + 2.0, z * 2.6), 0.30, 0.006)


JACKET = Wrap(JACKET_BODY, folds=jacket_folds)
SHIRT = Wrap(SHIRT_BODY, folds=shirt_folds)
WAIST = Wrap(SEAT)


def pocket(bm, slot, middle, half, low, high, bulge):
    """A big patch pocket sewn on the jacket. bulge: how far the things inside push it out."""
    sheet = []
    for v in steps(0.0, 1.0, 12):
        narrow = 1.0 - 0.10 * max(0.0, 1.0 - v / 0.18) ** 2                    # lower corners cut off
        sheet.append([JACKET.at(middle + half * narrow * u, low + (high - low) * v,
                                0.0045 + bulge * (1 - u * u) * math.sin(math.pi * min(1.0, 0.08 + 0.80 * v)))
                      for u in steps(-1.0, 1.0, 15)])
    cloth(bm, sheet, slot, 0.003)


def jacket(bm, canvas, horn):
    def uneven(a):
        return 0.050 * bump(a, 0.95, 0.18) - 0.006 * math.sin(a * 2 + 0.5)
    fronts = open_front(bm, JACKET, JACKET_EDGE, canvas, JACKET_HEM, 1.478, 0.020, 97, 0.005, hem=uneven, right=HOLSTER_EDGE)
    lapels(bm, JACKET, fronts, canvas, 1.13, 1.428, 0.066, 0.009, 0.003)
    collar(bm, JACKET, canvas, 0.90, 1.474, 0.024, 0.052, 0.010, 0.003)
    for middle in (1.42, FULL - 1.98):                                        # the right one sits behind the holster
        pocket(bm, canvas, middle, 0.40, 0.785, 0.945, 0.010)
        patch(bm, JACKET, canvas, (middle - 0.43, middle + 0.43), (0.925, 0.975), 0.0115, 0.003)
    pocket(bm, canvas, 0.98, 0.26, 1.205, 1.305, 0.004)                      # small one on the left of the chest
    buttons(bm, JACKET, horn, [(FULL - blend(HOLSTER_EDGE, z) - 0.09, z) for z in (1.10, 0.985)], 0.011, 0.003)

def shirt(bm, linen, horn):
    rows = []
    for z in heights(0.965, 1.475, 0.020):
        gap = max(0.002, blend(SHIRT_EDGE, z))
        rows.append([SHIRT.at(a, z) for a in steps(gap, FULL - gap, 97)])
    cloth(bm, rows, linen, 0.002)
    # The buttoned strip has as many rows as the shirt has folds, or the folds stick through it.
    cloth(bm, [[SHIRT.at(a, z, 0.0035) for a in steps(-0.11, 0.11, 8)] for z in heights(1.015, 1.335, 0.010)], linen, 0.004)
    collar(bm, SHIRT, linen, 0.50, 1.470, 0.028, 0.036, 0.014, 0.002, points=1.0)
    buttons(bm, SHIRT, horn, [(0.0, z) for z in (1.320, 1.250, 1.180, 1.110)], 0.0055, 0.006)

def trousers():
    seat = Wrap(SEAT, folds=lambda a, z: creases((math.cos(a) + 3.0, math.sin(a), z * 3), 0.35, 0.004))
    return garments.trousers(seat, LEG_PATH, LEG, seat=(0.772, 1.008), split=0.88, seed=21.0)


def belt(bm, leather, metal, wool):
    """A wide old belt with a plain buckle, the free end hanging past it, held by loops of the trousers."""
    low, high = BELT
    edges = steps(low, high, 4)
    cloth(bm, [[WAIST.at(a, z, 0.0050) for a in steps(0.0, FULL, 73)[:-1]] for z in edges], leather, 0.004, closed=True)
    # The free end lies on the belt, towards his left, and drops a little.
    cloth(bm, [[WAIST.at(a, z - 0.012 * (a / 0.62) ** 2, 0.0085 + 0.003 * (a / 0.62) ** 2) for a in steps(-0.16, 0.62, 16)]
               for z in edges], leather, 0.003)
    z = (low + high) / 2
    frame = [WAIST.at(a, z + h, 0.0115) for a, h in ((-0.19, -0.022), (0.17, -0.022), (0.20, -0.019), (0.20, 0.019),
                                                    (0.17, 0.022), (-0.19, 0.022), (-0.22, 0.019), (-0.22, -0.019))]
    rod(bm, frame, 0.0024, metal, sides=12, closed=True)
    rod(bm, [WAIST.at(a, z, d) for a, d in ((-0.20, 0.0125), (0.0, 0.0135), (0.215, 0.0135))], 0.0017, metal, sides=12)
    for a in (0.75, 1.75, BACK, FULL - 1.75, FULL - 1.02):                    # the last one clears the holster
        patch(bm, WAIST, wool, (a - 0.035, a + 0.035), (low - 0.010, high + 0.006), 0.0095, 0.003)


def sleeve(bm, arm, canvas, linen, horn, side):
    garments.sleeve(bm, arm, canvas, linen, horn, side, SLEEVE, seed=17.0, buttons=(0.012,), longer=0.018)


def boots(bm, leather, sole, metal, thread):
    """Lovecraft gives them a line of their own: each step a sharp blow on the rock."""
    work_boots(bm, leather, sole, metal, thread, foot=(0.102, 0.004), turn_out=12.0)


def holster_place():
    """Where the revolver sits when it is in the holster: on the belt at the front of his right hip."""
    a, z = FULL - 0.66, sum(BELT) / 2
    out = WAIST.normal(a, z)
    out = Vector((out.x, out.y, 0)).normalized()
    down = (Vector((0, 0, -1)) + out * 0.16).normalized()                      # the hip pushes the muzzle out
    ahead = Vector((0, 0, 1)).cross(out)
    ahead = ahead if ahead.y < 0 else -ahead
    side = ahead.cross(down)
    spot = WAIST.at(a, z, 0.0335) - ahead * 0.056 - down * 0.022
    return Matrix.Translation(spot) @ Matrix((down, side, ahead)).transposed().to_4x4()


def strap(bm, layers, leather, can, can_eyes):
    """From the can at his left hip across the chest, over the right shoulder and down the back."""
    taut_strap(bm, layers, leather, can, (-0.108, 0, 1.440), can_eyes, 0.030, 0.0045, 0.0028)


def flat_cap(bm, tweed):
    """A flat cap: a wide soft top pulled forward onto a short stiff peak."""
    place = Matrix.Translation((0, 0.004, 1.672)) @ Matrix.Rotation(math.radians(7), 4, "X")

    def ring(wide, front, back, z, dip=0.0, rough=0.0):
        """dip: how much lower the front is than the back."""
        row = []
        for a in steps(0.0, FULL, 65)[:-1]:
            s, c = math.sin(a), math.cos(a)
            p = Vector((wide * s, -(front if c > 0 else back) * c, z - dip * (0.5 + 0.5 * c) ** 1.5))
            grow = 1.0 + crumple((s * 1.3, c * 1.3, z * 9), 0.5, rough) + 0.4 * rough * math.cos(8 * a + 0.6)
            row.append(place @ Vector((p.x * grow, p.y * grow, p.z + crumple((p.x, p.y, 3.0), 0.05, rough * 0.05))))
        return row
    rows = [ring(0.076, 0.097, 0.110, 0.004), ring(0.085, 0.105, 0.119, 0.000), ring(0.090, 0.110, 0.123, 0.008),
            ring(0.101, 0.130, 0.130, 0.022, 0.012, 0.03), ring(0.109, 0.146, 0.134, 0.036, 0.026, 0.05),
            ring(0.110, 0.148, 0.133, 0.044, 0.030, 0.05), ring(0.104, 0.136, 0.125, 0.057, 0.034, 0.05),
            ring(0.087, 0.112, 0.106, 0.073, 0.034, 0.05), ring(0.062, 0.080, 0.076, 0.085, 0.024, 0.04),
            ring(0.034, 0.044, 0.042, 0.092, 0.010, 0.03), ring(0.014, 0.018, 0.017, 0.094, 0.002)]
    middle = sum(rows[-1], Vector()) / 64
    grid(bm, [*rows, [middle] * 64], tweed, closed=True)
    rod(bm, [middle - Vector((0, 0, 0.002)), middle + Vector((0, 0, 0.003)), middle + Vector((0, 0, 0.0045))],
        [0.0075, 0.0065, 0.002], tweed, sides=16)                             # the covered button
    peak = []
    for t in steps(0.0, 1.0, 7):
        row = []
        for u in steps(-1.0, 1.0, 25):
            a, reach = 1.02 * u, 0.054 * (1 - abs(u) ** 2.6) * t
            row.append(place @ Vector(((0.084 + reach * 0.6) * math.sin(a), -(0.104 + reach) * math.cos(a),
                                       0.005 - 0.36 * reach - 0.012 * t * u * u)))
        peak.append(row)
    cloth(bm, peak[::-1], tweed, 0.004)