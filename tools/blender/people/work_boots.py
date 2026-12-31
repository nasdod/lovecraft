"""Heavy laced work boots of about 1905: toe cap, laces through metal eyelets, stitched
welt, a high heel of leather layers with an iron plate, nails under the sole.

Without the iron they are the quiet boots of a townsman.
A boot is drawn at the origin, heel towards +Y, and then set on its foot.
"""
import math

import bmesh
from mathutils import Matrix, Vector

from shapes.cloth import cloth, crumple
from shapes.curves import blend, bump, steps
from shapes.mesh import UV_SCALE, grid, lay_texture
from shapes.solid import lathe, rod

FULL = 2 * math.pi
SOLE, WELT = 0.010, 0.0045             # thickness
# Along the foot, heel to toe. Under the heel the foot is high, at the ball it is on the ground, the toe lifts again.
GROUND = {0.080: 0.026, 0.000: 0.026, -0.030: 0.021, -0.075: 0.005, -0.110: 0.0015, -0.160: 0.003, -0.205: 0.011}
# {y: (half width, height above the welt, how much narrower the top is)}
UPPER = {0.0790: (0.0070, 0.030, 0.0), 0.0755: (0.0165, 0.066, 0.05), 0.0710: (0.0230, 0.088, 0.09), 0.0640: (0.0290, 0.110, 0.13),
         0.0560: (0.0335, 0.128, 0.18), 0.045: (0.0370, 0.140, 0.22),
         0.005: (0.0375, 0.146, 0.26), -0.025: (0.0365, 0.118, 0.32), -0.055: (0.0385, 0.090, 0.38), -0.085: (0.0430, 0.071, 0.36),
         -0.115: (0.0475, 0.061, 0.28), -0.145: (0.0475, 0.057, 0.20), -0.170: (0.0410, 0.051, 0.15), -0.188: (0.0280, 0.040, 0.10),
         -0.1975: (0.0110, 0.024, 0.0)}
OUTLINE = [(0.080, 0.009), (0.0765, 0.0185), (0.071, 0.0265), (0.063, 0.0325), (0.053, 0.0365), (0.040, 0.038), (0.000, 0.036), (-0.040, 0.039), (-0.080, 0.046), (-0.115, 0.051),
           (-0.150, 0.049), (-0.176, 0.040), (-0.193, 0.026), (-0.201, 0.010)]            # (y, half width) of the sole
HEEL = 0.006                           # the heel ends here, towards the toes
EYELETS = [-0.022, -0.036, -0.050, -0.064, -0.078]


def inward(y):
    """Feet aren't symmetrical: the toe points a little to the inside."""
    return -0.009 * max(0.0, min(1.0, (-0.04 - y) / 0.14)) ** 1.5


FLOOR = 2.2                            # the angle where the leather meets the welt


def leather_at(y, a, out=0.0):
    """A point on the leather. a: angle from the top, positive to the outside. out: metres off the surface."""
    def raw(y, a):
        wide, high, pinch = blend(UPPER, y)
        s, c = math.sin(a), math.cos(a)
        low = max(0.0, (abs(a) - math.pi / 2) / (FLOOR - math.pi / 2))         # 0 at the widest place, 1 on the welt
        up = 0.5 + 0.5 * c ** 0.8 if c > 0 else 0.5 * (1.0 - low)
        s = math.copysign(1.0 + 0.02 * low, a) if low else s                  # the wall goes straight down
        walked = -0.0022 * max(0.0, c) * (bump(y, -0.094, 0.0045) + bump(y, -0.107, 0.0050) + 0.6 * bump(y, -0.119, 0.0045))
        sag = 0.0020 * math.sin(y * 420 + 1.5 * s) * bump(y, 0.005, 0.030) * abs(s)
        x = (wide + sag) * (1 - pinch * max(0.0, c)) * math.copysign(abs(s) ** 0.75, s)
        return Vector((x + inward(y), y, blend(GROUND, y) + SOLE + WELT + high * up + walked + crumple((x, y, up * 0.05), 0.03, 0.0016) * up))
    e = 0.0015
    y = min(max(y, -0.1960), 0.0775) if out else y
    b = max(-FLOOR + 0.04, min(FLOOR - 0.04, a))
    normal = (raw(y - e, b) - raw(y + e, b)).cross(raw(y, b + 0.03) - raw(y, b - 0.03))
    return raw(y, a) + normal.normalized() * out if out else raw(y, a)


def outline(grow, low=-1.0, high=1.0):
    """The sole seen from above, `grow` metres larger, between two places along the foot."""
    table, heel, toe = dict(OUTLINE), OUTLINE[0][0], OUTLINE[-1][0]
    ends = max(toe, low), min(heel, high)
    ys = [ends[0] + (ends[1] - ends[0]) * (0.5 - 0.5 * math.cos(t)) for t in steps(math.pi, 0.0, 33)]  # denser at both ends
    half = [(y + grow * ((y - (toe + heel) / 2) / ((heel - toe) / 2)) ** 5, blend(table, y) + grow) for y in ys]
    return [(w + inward(y), y) for y, w in half] + [(-w + inward(y), y) for y, w in reversed(half)]


def slab(bm, ring, bottom, top, slot, lid=True):
    """A layer of the sole, following the foot. bottom, top: metres above GROUND. lid=False leaves the top open.

    Returns the points of its upper edge.
    """
    rows = []
    for h in (bottom, bottom + 0.0008, top - 0.0008, top):
        middle = Vector((sum(x for x, _ in ring) / len(ring), sum(y for _, y in ring) / len(ring), 0))
        shrink = 0.985 if h in (bottom, top) else 1.0
        rows.append([Vector((middle.x + (x - middle.x) * shrink, middle.y + (y - middle.y) * shrink, blend(GROUND, y) + h)) for x, y in ring])
    # Closed with strips from side to side, because the sole is curved.
    n = len(ring)
    made = grid(bm, [row[::-1] for row in rows], slot, closed=True)
    for row, turn in ((rows[0], -1), (rows[-1], 1))[:1 + lid]:
        pairs = [[row[i], row[n - 1 - i]] for i in range(n // 2)]
        grid(bm, pairs[::turn], slot)
    return made[-1]


def lay_flat(bm, faces):
    """UVs in real size for small flat faces: seen from above, or from the front for the toe and the heel."""
    uv = bm.loops.layers.uv.active
    for face in faces:
        face.normal_update()
        for loop in face.loops:
            x, y, z = loop.vert.co
            loop[uv].uv = (x / UV_SCALE, (y if abs(face.normal.z) > 0.5 else z) / UV_SCALE)


def stitches(bm, points, slot, every=0.0052, long=0.0034, thick=0.00055):
    """Thread along a line of points: short pieces with gaps."""
    lengths = [0.0]
    for a, b in zip(points, points[1:]):
        lengths.append(lengths[-1] + (b - a).length)

    def spot(d):
        i = next((k for k in range(len(points) - 2) if d <= lengths[k + 1]), len(points) - 2)
        return points[i].lerp(points[i + 1], (d - lengths[i]) / max(1e-9, lengths[i + 1] - lengths[i]))
    d = every / 2
    while d + long < lengths[-1]:
        rod(bm, [spot(d), spot(d + long)], thick, slot, sides=5)
        d += every


def overlay(bm, slot, edge, reach, angles, columns=33, rows=12, tip=False):
    """A second piece of leather sewn on top. edge(a) -> where it starts along the foot; reach: where it ends. tip: close it over the toe."""
    sheet = [[leather_at(edge(a) + (reach - edge(a)) * t, a, 0.0013) for a in steps(*angles, columns)] for t in steps(0.0, 1.0, rows)]
    if tip:
        end = foot_end(-0.1975) + Vector((0, -0.0012, 0))
        sheet += [[end.lerp(p, share) - Vector((0, 0.0009, 0)) for p in sheet[-1]] for share in (0.6, 0.02)]
    outer, inner = cloth(bm, sheet[::-1] if reach < edge(0) else sheet, slot, 0.0015)
    lay_texture(bm, outer, columns // 2)


def foot_end(y):
    """The middle of the leather's lower edge at the heel or the toe."""
    return (leather_at(y, FLOOR) + leather_at(y, -FLOOR)) / 2


def quarter_edge(a):
    """Front edge of the side pieces: it swings back towards the sole."""
    return -0.087 + 0.052 * max(0.0, (abs(a) - 0.55) / 1.6) ** 1.3


def upper(bm, leather, thread):
    """The leather, open below. Returns the points of its lower edge, all round."""
    rows = [[leather_at(y, a) for a in steps(-FLOOR, FLOOR, 41)]
            for y in (0.0790, 0.0780, 0.0768, 0.0755, 0.0735, 0.0710, 0.0680, *steps(0.0640, -0.080, 22), *steps(-0.085, -0.125, 18), *steps(-0.130, -0.185, 14),
                      -0.188, -0.192, -0.195, -0.1975)]
    made = grid(bm, rows[::-1], leather)
    lay_texture(bm, made, 20)
    ends = []
    for row, y, turn in ((made[0], -0.1975, 1), (made[-1], 0.0790, -1)):       # close the toe and the heel
        middle = bm.verts.new(foot_end(y))
        ends.append(middle)
        for a, b in zip(row, row[1:]):
            bm.faces.new((middle, b, a)[::turn]).material_index = leather
        lay_flat(bm, [f for f in middle.link_faces])
    welted = [ends[0], *(row[-1] for row in made), ends[1], *(row[0] for row in reversed(made))]

    def cap(a):
        return -0.143 - 0.007 * math.cos(a)
    overlay(bm, leather, cap, -0.1955, (-FLOOR, FLOOR), tip=True)
    for back in (0.0035, 0.0065):
        stitches(bm, [leather_at(cap(a) - back, a, 0.0014) for a in steps(-2.12, 2.12, 61)], thread)
    for side in (1, -1):                                                       # the side pieces with the eyelets
        inner, outer = 0.34, FLOOR
        angles = (inner, outer) if side > 0 else (-outer, -inner)
        overlay(bm, leather, quarter_edge, 0.030, angles, columns=23, rows=20)
        for back in (0.0035, 0.0065):
            stitches(bm, [leather_at(quarter_edge(a) + back, side * a, 0.0014) for a in steps(inner + 0.05, 2.12, 31)], thread)
        stitches(bm, [leather_at(y, side * (inner + 0.36), 0.0014) for y in steps(-0.078, -0.012, 21)], thread)
        overlay(bm, leather, lambda a: 0.030 + 0.010 * math.cos(2 * a), 0.0765, (1.05, FLOOR) if side > 0 else (-FLOOR, -1.05), columns=13)
        stitches(bm, [leather_at(0.0335 + 0.010 * math.cos(2 * a), side * a, 0.0014) for a in steps(1.1, 2.12, 21)], thread)
    return welted


def laces(bm, metal, lace):
    """Crossed over the tongue, through brass eyelets."""
    a = 0.34 + 0.15
    for side in (1, -1):
        for y in EYELETS:
            middle = leather_at(y, side * a, 0.0016)
            n = (leather_at(y, side * a, 0.0040) - middle).normalized()
            turn = Matrix.Translation(middle) @ Vector((0, 0, 1)).rotation_difference(n).to_matrix().to_4x4()
            before = len(bm.verts)
            lathe(bm, [(0.0016, -0.001), (0.0034, -0.001), (0.0034, 0.0004), (0.0028, 0.0010), (0.0020, 0.0009), (0.0016, 0.0002)], metal, 14)
            for v in list(bm.verts)[before:]:
                v.co = turn @ v.co
        for back, front in zip(EYELETS, EYELETS[1:]):
            high = 0.0042 if side > 0 else 0.0026                              # one lace lies over the other
            rod(bm, [leather_at(front, side * a, 0.0012), leather_at(front * 0.75 + back * 0.25, side * a * 0.6, 0.0034),
                     leather_at((front + back) / 2, 0.0, high), leather_at(front * 0.25 + back * 0.75, -side * a * 0.6, 0.0034),
                     leather_at(back, -side * a, 0.0012)], 0.0012, lace, sides=10)
    rod(bm, [leather_at(EYELETS[-1], x * a, h) for x, h in ((-1, 0.0012), (-0.5, 0.0030), (0, 0.0030), (0.5, 0.0030), (1, 0.0012))],
        0.0012, lace, sides=10)


def bottom(bm, sole, metal, thread, leather_edge, iron):
    """leather_edge: the points upper() returned. The welt is sewn to them, so boot and sole are one piece."""
    welt = outline(0.0035)
    rim = slab(bm, welt, SOLE, SOLE + WELT, sole, lid=False)
    loops = [bm.edges.get((a, b)) for ring in (rim, leather_edge) for a, b in zip(ring, ring[1:] + ring[:1])]
    joined = bmesh.ops.bridge_loops(bm, edges=loops)["faces"]
    for face in joined:
        face.material_index = sole
        face.normal_update()
    if sum(f.normal.z * f.calc_area() for f in joined) < 0:
        bmesh.ops.reverse_faces(bm, faces=joined)
    lay_flat(bm, joined)
    slab(bm, outline(0.0022), 0.0, SOLE - 0.0006, sole)
    ring = [Vector((x * 0.965 + inward(y) * 0.035, y * 0.985, blend(GROUND, y) + SOLE + WELT + 0.0002)) for x, y in welt]
    stitches(bm, ring, thread, every=0.0062, long=0.0042, thick=0.0007)
    top = GROUND[0.0]
    for k, grow in enumerate((0.0004, -0.0006, 0.0006, -0.0002)):              # the heel: four layers of leather
        low = 0.003 - top + (top - 0.003) * k / 4
        slab(bm, outline(grow, low=HEEL), low + 0.0003, low + (top - 0.003) / 4, sole)
    if not iron:
        return
    # An iron plate shaped like a small horseshoe under the heel: the "sharp and incisive blows".
    outer = outline(0.0002, low=HEEL + 0.004)
    inner = [(x * 0.62, HEEL + 0.004 + (y - HEEL - 0.004) * 0.80) for x, y in outer]
    outer, inner = (ring_[33:] + ring_[:33] for ring_ in (outer, inner))       # open towards the toes
    rows = [[Vector((x, y, z)) for x, y in ring_] for ring_, z in ((outer, 0.0045), (outer, 0.0), (inner, 0.0), (inner, 0.0045))]
    grid(bm, rows, metal)
    nails = [(x * 0.80 + inward(y) * 0.2, y * 0.94) for x, y in outline(0.0, high=-0.055)[1::4]]
    nails += [(x + inward(y), y) for y in (-0.085, -0.115, -0.145) for x in (-0.013, 0.013)]
    for x, y in nails:
        before = len(bm.verts)
        lathe(bm, [(0, -0.0022), (0.0022, -0.0018), (0.0038, -0.0002), (0.0038, 0.001), (0, 0.001)], metal, 10)
        for v in list(bm.verts)[before:]:
            v.co += Vector((x, y, blend(GROUND, y)))


def work_boots(bm, leather, sole, metal, thread, foot, turn_out, iron=True):
    """Both boots. foot: where the left one stands, (x, y). turn_out: degrees. iron: nails and a plate under the heel."""
    for side in (1, -1):
        before = len(bm.verts)
        faces = len(bm.faces)
        edge = upper(bm, leather, thread)
        laces(bm, metal, thread)
        bottom(bm, sole, metal, thread, edge, iron)
        place = Matrix.Translation((side * foot[0], foot[1], 0)) @ Matrix.Rotation(math.radians(turn_out * side), 4, "Z")
        for v in list(bm.verts)[before:]:
            v.co = place @ Vector((v.co.x * side, v.co.y, v.co.z))
        if side < 0:                                                           # mirrored, so the faces look inside
            for face in list(bm.faces)[faces:]:
                face.normal_flip()