"""The hero's clothes: plain, worn country dress of about 1905.

After the photo of Mammoth Cave guides Ars chose (the man on the left): soft
wide-brimmed hat, open jacket, buttoned waistcoat, shirt open at the neck,
loose trousers. No tie, no overcoat. Every function adds one garment to an open
bmesh. Layers share one body table: shirt < waistcoat < jacket.
"""
import math

import bmesh
from mathutils import Matrix, Vector

from shapes.cloth import Wrap, cloth, creases, crumple, patch
from shapes.curves import blend, bump, smooth_path, steps
from shapes.flesh import limb, melt
from shapes.mesh import grid, new_bmesh
from shapes.solid import lathe, rod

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
# Trouser leg radius, hip to hem
LEG = {0.0: 0.074, 0.06: 0.088, 0.16: 0.096, 0.35: 0.087, 0.55: 0.079, 0.80: 0.074, 1.0: 0.075}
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


def heights(low, high, step):
    return steps(low, high, max(2, round((high - low) / step) + 1))


def open_front(bm, wrap, edge, slot, low, high, step, columns, thickness, hem=None):
    """A garment open at the front: from one edge round the back to the other.

    hem(angle from the front) -> metres the lower edge moves up (+) or down (-).
    """
    rows = []
    for z in heights(low, high, step):
        gap = max(0.004, blend(edge, z))
        fade = max(0.0, 1.0 - (z - low) / 0.12)
        row = []
        for t in steps(0.0, 1.0, columns):
            t -= 0.6 * math.sin(FULL * t) / FULL                              # more points at the front, where edges show
            a = gap + (FULL - 2 * gap) * t
            shift = hem(min(a, FULL - a)) * fade if hem else 0.0
            row.append(wrap.at(a, z + shift))
        rows.append(row)
    cloth(bm, rows, slot, thickness)


def lapels(bm, wrap, edge, slot, low, high, widest, out, thickness):
    """Turned-back fronts: narrow at the lowest button, widest just under the collar."""
    for side in (1, -1):
        sheet = []
        for z in heights(low, high, 0.018):
            t = (z - low) / (high - low)
            wide = widest * (0.12 + 0.88 * min(1.0, t / 0.80) ** 0.8)
            wide *= 1.0 if t < 0.82 else 1.0 - 1.9 * (t - 0.82)               # the notch
            start = blend(edge, z) - 0.02
            line = [wrap.at(side * (start + wide / 0.16 * u), z, out * (0.45 + 0.55 * min(1.0, 2.5 * u)))
                    for u in steps(0.0, 1.0, 6)]
            sheet.append(line if side > 0 else line[::-1])
        cloth(bm, sheet, slot, thickness)


def collar(bm, wrap, slot, start, top, stand, fall, out, thickness, points=0.0):
    """Stands up behind the neck, turns over and lies on the shoulders.

    points = how much longer it falls at its two front ends (shirt collar points).
    """
    angles = steps(start, FULL - start, 41)

    def row(share, h, up=0.0):
        line = []
        for a in angles:
            way = (a - start) / (FULL - 2 * start)                            # 0 and 1 at the front ends
            back = 0.55 + 0.45 * min(1.0, 1.4 * math.sin(way * math.pi))
            longer = 1.0 + points * (bump(way, 0.0, 0.07) + bump(way, 1.0, 0.07))
            line.append(wrap.at(a, top - fall * longer * share, h) + Vector((0, 0, up * back)))
        return line
    rows = [row(0, 0.0), row(0, 0.001, stand * 0.6), row(0, 0.004, stand), row(0, 0.009, stand * 0.92),
            row(0, out + 0.004, stand * 0.45), row(0.35, out + 0.003), row(0.7, out + 0.001), row(1.0, out)]
    cloth(bm, [r[::-1] for r in rows], slot, thickness)


def buttons(bm, wrap, slot, spots, radius, out):
    for a, z in spots:
        n = wrap.normal(a, z)
        p = wrap.at(a, z, out)
        rod(bm, [p - n * 0.002, p + n * 0.0025], radius, slot, sides=12)


def jacket(bm, tweed, horn):
    def rounded(a):
        return 0.045 * bump(a, 0.70, 0.16) - 0.004 * math.sin(a * 3)           # front corners cut away
    open_front(bm, JACKET, JACKET_EDGE, tweed, JACKET_HEM, 1.508, 0.020, 97, 0.005, hem=rounded)
    lapels(bm, JACKET, JACKET_EDGE, tweed, 1.12, 1.455, 0.074, 0.009, 0.003)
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
    collar(bm, SHIRT, linen, 0.46, 1.500, 0.030, 0.034, 0.014, 0.002, points=0.9)
    buttons(bm, SHIRT, horn, [(FULL - 0.03, 1.37), (FULL - 0.03, 1.31)], 0.0050, 0.003)


def trousers():
    """Loose, heavy, never pressed: creases fan out at the hips, behind the knees and at the hem.

    Seat and legs are melted into one piece, so nothing shows where they meet."""
    bm, wool = new_bmesh(), 0
    top = Wrap(JACKET_BODY, TROUSERS_IN, lambda a, z: creases((math.cos(a), math.sin(a), z * 3), 0.35, 0.004))
    rows = [[top.at(a, z, -0.40 * max(0.0, 0.90 - z)) for a in steps(0, FULL, 49)[:-1]] for z in steps(0.79, 1.02, 11)]
    rows = [[sum(rows[0], Vector()) / 48] * 48, *rows, [sum(rows[-1], Vector()) / 48] * 48]
    grid(bm, rows, wool, closed=True)
    for side in (1, -1):
        path = smooth_path([(side * 0.086, 0.002, 0.94), (side * 0.094, -0.004, 0.72), (side * 0.099, -0.012, 0.50),
                            (side * 0.102, 0.004, 0.28), (side * 0.104, 0.012, 0.045)], 15)

        def width(t):
            r = blend(LEG, t)
            return r * 0.97, r * 1.05

        def folds(t, a, side=side):
            around = (math.cos(a), math.sin(a))
            inner = 0.5 - 0.5 * math.sin(a) * side                            # 1 on the inside of the leg
            stray = crumple((*around, t * 5.0 + side * 9), 0.8, 5.0)              # so no two folds run alike
            hip = 0.0050 * bump(t, 0.13, 0.10) * math.sin(t * 80 + 2.6 * a * side + stray) * (0.4 + 0.6 * inner)
            knee = 0.0048 * bump(t, 0.52, 0.08) * math.sin(t * 100 + 2.5 * math.cos(a) + stray) * (0.75 - 0.25 * math.cos(a))
            stack = 0.0062 * bump(t, 0.89, 0.075) * math.sin(t * 95 + 1.8 * math.cos(a + side) + stray) * (0.75 + 0.25 * math.cos(a))
            worn = creases((around[0], around[1], t * 3.5 + side * 5), 0.42, 0.0075)
            return hip + knee + stack + worn + crumple((*around, t * 6 + side * 3), 0.6, 0.010)
        limb(bm, path, width, wool, (0, -1, 0), sides=32, folds=folds, cap=True)
    return melt(bm, voxel=0.0055, smooth=3, faces=14000)


def sleeve(bm, arm, tweed, linen, horn, side):
    """Jacket sleeve with the shirt cuff showing.

    This is the sleeve the guide clutches at the end, so it gets the most folds."""
    shoulder, elbow, wrist = (Vector(p) for p in arm)
    path = smooth_path([(side * 0.110, 0.0, shoulder.z + 0.010), shoulder, shoulder.lerp(elbow, 0.5), elbow,
                        elbow.lerp(wrist, 0.5), wrist], 13)

    def width(t):
        r = blend(SLEEVE, t)
        return r * 0.95, r * 1.06

    def folds(t, a):
        around = (math.cos(a), math.sin(a))
        free = min(1.0, max(0.0, (t - 0.12) / 0.12)) * min(1.0, (1.0 - t) / 0.05)   # calm at the seam and the hem
        inner = 0.60 + 0.40 * around[0]                                       # the bend creases at the front
        stray = crumple((*around, t * 4.0 + side * 9), 0.8, 4.5)
        elbow_folds = 0.0066 * bump(t, 0.57, 0.10) * math.sin(t * 90 + 2.4 * math.sin(a) + stray) * inner
        slack = 0.0055 * bump(t, 0.85, 0.09) * math.sin(t * 85 + 2.0 * math.cos(a + 1.0) + stray)
        upper = 0.0035 * bump(t, 0.33, 0.09) * math.sin(t * 70 + 2.8 * math.cos(a + 0.5) + stray)
        worn = creases((*around, t * 4.0 + side * 5), 0.45, 0.006)
        return (elbow_folds + slack + upper + worn) * free + crumple((*around, t * 6 + side * 5), 0.6, 0.006)
    front = (0, -1, 0)
    limb(bm, path, width, tweed, front, sides=32, folds=folds, thickness=0.004)
    down = (wrist - elbow).normalized()
    limb(bm, [wrist - down * d for d in (0.050, 0.010, -0.010)], lambda t: (0.036, 0.040), linen, front,
         sides=24, thickness=0.002)                                           # shirt cuff
    outward = down.cross(Vector(front)).normalized()
    outward = outward if outward.x * side > 0 else -outward
    for d in (0.022, 0.040, 0.058):
        spot = wrist - down * d + outward * 0.040 + Vector((0, 0.030, 0))
        rod(bm, [spot, spot + outward * 0.0075], 0.0065, horn, sides=12)


def boots(bm, leather, sole):
    """Ankle boots with soft soles: quieter than the guide's iron heels."""
    # Along the foot: (y, half width, height of the leather)
    upper = [(0.074, 0.016, 0.060), (0.068, 0.030, 0.100), (0.045, 0.037, 0.150), (0.005, 0.038, 0.155),
             (-0.030, 0.038, 0.118), (-0.065, 0.042, 0.088), (-0.105, 0.047, 0.068), (-0.145, 0.045, 0.054),
             (-0.175, 0.036, 0.044), (-0.192, 0.018, 0.034)]
    outline = [(0.080, 0.018), (0.070, 0.033), (0.040, 0.037), (0.000, 0.035), (-0.040, 0.039), (-0.080, 0.047),
               (-0.115, 0.051), (-0.150, 0.048), (-0.180, 0.037), (-0.200, 0.018)]
    for side in (1, -1):
        turn = Matrix.Translation((side * 0.104, 0.004, 0)) @ Matrix.Rotation(math.radians(9 * side), 4, "Z")
        rows = []
        for y, wide, high in upper:
            row = []
            for k in range(20):
                a = FULL * k / 20
                s, c = math.sin(a), math.cos(a)
                z = 0.020 + (high - 0.020) * (0.5 + 0.5 * math.copysign(abs(c) ** 0.8, c))
                pinch = 1.0 - 0.18 * max(0.0, c)
                row.append(turn @ Vector((wide * pinch * math.copysign(abs(s) ** 0.8, s), y, z)))
            rows.append(row)
        rows = [[sum(rows[0], Vector()) / 20] * 20, *rows, [sum(rows[-1], Vector()) / 20] * 20]
        grid(bm, [r[::-1] for r in rows], leather, closed=True)
        ring = outline + [(y, -w) for y, w in reversed(outline)]
        for low, high, part in ((0.010, 0.024, ring), (0.0, 0.012, [p for p in ring if p[0] > 0.0 or p[0] == 0.0])):
            flat = [turn @ Vector((x, y, low)) for y, x in part]
            lid = [turn @ Vector((x, y, high)) for y, x in part]
            mid_low, mid_high = sum(flat, Vector()) / len(flat), sum(lid, Vector()) / len(lid)
            n = len(part)
            grid(bm, [r[::-1] for r in ([mid_low] * n, flat, lid, [mid_high] * n)], sole, closed=True)
        for y, z in ((-0.036, 0.117), (-0.052, 0.101), (-0.068, 0.090), (-0.084, 0.081)):       # laces
            rod(bm, [turn @ Vector((-0.016, y, z - 0.003)), turn @ Vector((0, y - 0.004, z + 0.004)),
                     turn @ Vector((0.016, y, z - 0.003))], 0.0022, sole, sides=10)

    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)                # close the toe, heel and sole middles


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