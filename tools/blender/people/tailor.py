"""Pieces that clothes are sewn from: fronts, lapels, collars, buttons.

Every piece lies on a Wrap (shapes\\cloth.py), so a garment is a body table plus
a few of these. Whole garments that several people wear are in garments.py.
"""
import math

from mathutils import Vector, geometry

from shapes.cloth import cloth
from shapes.curves import blend, bump, steps
from shapes.mesh import UV_SCALE
from shapes.solid import rod

FULL = 2 * math.pi


def heights(low, high, step):
    return steps(low, high, max(2, round((high - low) / step) + 1))


def open_front(bm, wrap, edge, slot, low, high, step, columns, thickness, hem=None, right=None):
    """A garment open at the front: from one edge round the back to the other.

    hem(angle from the front) -> metres the lower edge moves up (+) or down (-).
    right: another edge for the person's right front, when the two differ.
    Returns its two front edges, his left first: [(angle, height, outer point, inner point)] from the hem up.
    """
    rows, edges = [], ([], [])
    for z in heights(low, high, step):
        gap = max(0.004, blend(edge, z))
        other = max(0.004, blend(right, z)) if right else gap
        fade = max(0.0, 1.0 - (z - low) / 0.12)
        row = []
        for t in steps(0.0, 1.0, columns):
            t -= 0.6 * math.sin(FULL * t) / FULL                              # more points at the front, where edges show
            a = gap + (FULL - gap - other) * t
            shift = hem(min(a, FULL - a)) * fade if hem else 0.0
            row.append(wrap.at(a, z + shift))
        rows.append(row)
        edges[0].append((gap, z))
        edges[1].append((-other, z))
    outer, inner = cloth(bm, rows, slot, thickness)
    return [[(a, z, outer[r][end], inner[r][end]) for r, (a, z) in enumerate(edge)] for edge, end in zip(edges, (0, -1))]


def lapels(bm, wrap, fronts, slot, low, high, widest, out, thickness):
    """Turned-back fronts, sewn on: they grow out of the edges of the coat, so the coat stays one piece of cloth.

    fronts: the two edges open_front() returned. They start as a point at `low`, are widest just
    under the collar, end in the notch at `high` and run on under the collar as a narrow strip.
    """
    uv = bm.loops.layers.uv.active
    across = steps(0.0, 1.0, 7)[1:]

    def sew(corners, flip):
        face = bm.faces.new([c[0] for c in (corners[::-1] if flip else corners)])
        face.material_index = slot
        for loop in face.loops:
            loop[uv].uv = next(c[1] for c in corners if c[0] is loop.vert)

    for side, edge in zip((1, -1), fronts):
        edge = [e for e in edge if e[1] > low]
        for (_, _, a, b), (_, _, c, d) in zip(edge, edge[1:]):                 # open the hem of the front
            bm.faces.remove(next(f for f in a.link_faces if {a, b, c, d} == set(f.verts)))
        rows = []
        for n, (angle, z, outside, inside) in enumerate(edge):
            t = (z - edge[0][1]) / (high - edge[0][1])
            wide = widest * min(1.0, t / 0.80)
            wide *= 1.0 if t < 0.82 else 1.0 - 1.9 * (t - 0.82) if t <= 1.0 else 0.30                # the notch
            lift = out * min(1.0, t / 0.15) if t <= 1.0 else thickness + 0.0015
            v = z / UV_SCALE
            top, under = [(inside, (-0.011 / UV_SCALE, v))], [(outside, (-0.005 / UV_SCALE, v))]
            if n:                                                             # the cloth rolls round the edge
                soft = min(1.0, 0.25 + t / 0.25)
                for ahead, height, behind, u in ((0.014, -0.001, 0.002, -0.007), (0.013, thickness + 0.0005, 0.005, -0.003)):
                    top.append((bm.verts.new(wrap.at(angle - side * ahead * soft, z, height)), (u / UV_SCALE, v)))
                    under.append((bm.verts.new(wrap.at(angle + side * behind, z, 0.0004)), (0.5 * u / UV_SCALE, v)))
            for u in across if n else ():
                a = angle + side * (0.008 + wide / 0.16 * u)
                height = lift * (0.45 + 0.55 * min(1.0, 2.5 * u))
                face = wrap.at(a, z, max(height, thickness + 0.001))
                place = (wide * u / UV_SCALE, v)
                top.append((bm.verts.new(face), place))
                under.append((bm.verts.new(face - wrap.normal(a, z) * thickness), place))
            rows.append((top, under))
        last = len(across) + 2
        for n, ((top, under), (top2, under2)) in enumerate(zip(rows, rows[1:])):
            for i in range(last):
                if n:
                    sew([top[i], top[i + 1], top2[i + 1], top2[i]], side < 0)
                    sew([under[i], under2[i], under2[i + 1], under[i + 1]], side < 0)
                else:                                                         # everything starts at one point
                    sew([*(top if i == 0 else ()), under[0], top2[i + 1], top2[i]], side < 0)
                    sew([under[0], under2[i], under2[i + 1]], side < 0)
            sew([*(top[-1:] if n else ()), under[-1], under2[-1], top2[-1]], side < 0)
        top, under = rows[-1]
        for i in range(last):
            sew([top[i], top[i + 1], under[i + 1], under[i]], side < 0)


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


def taut_strap(bm, layers, slot, low, high, ends, width, out, thickness, rows=72):
    """A strap pulled tight round the body, over one shoulder: (the front end, the back end) hold the load.

    layers: finished bmeshes it lies on. low, high: the middle of the load and a
    point on the shoulder. The strap is the shortest loop round a slice of the body, so it
    bridges hollows the way a tight strap does.
    """
    low, high = (Vector((p[0], 0, p[2])) for p in (low, high))
    along = (high - low).normalized()
    across = along.cross(Vector((0, 1, 0))).normalized()
    middle = low.lerp(high, 0.5)
    first, last = (Vector(e) for e in ends)

    def flat(p):
        return Vector((middle.y - p.y, (p - middle).dot(along)))
    turns = [math.atan2(*reversed(flat(e))) for e in (first, last)]
    turns[1] += FULL if turns[1] < turns[0] else 0.0
    sheet = []
    for share in (-0.5, -0.17, 0.17, 0.5):
        spot = middle + across * width * share
        cut = [flat(first), flat(last)]
        for near in (-0.17, 0.0, 0.17):                                       # so nothing sticks through between two lines
            line_at = spot + across * width * near
            for layer in layers:
                for edge in layer.edges:
                    a, b = (v.co for v in edge.verts)
                    da, db = (a - line_at).dot(across), (b - line_at).dot(across)
                    if da * db < 0.0:
                        p = flat(a.lerp(b, da / (da - db)))
                        if p.y > min(cut[0].y, cut[1].y):
                            cut.append(p)
        hull = [cut[i] for i in geometry.convex_hull_2d(cut)]
        line = []
        for t in steps(*turns, rows):
            ray = Vector((math.cos(t), math.sin(t)))
            hits = [geometry.intersect_line_line_2d(Vector((0, 0)), ray * 2.0, a, b) for a, b in zip(hull, hull[1:] + hull[:1])]
            far = max((h.length for h in hits if h), default=0.0) + out
            line.append(spot + Vector((0, -1, 0)) * ray.x * far + along * ray.y * far)
        sheet.append(line)
    cloth(bm, sheet, slot, thickness)