"""Cloth: a surface wrapped round a body, with real thickness, folds and creases.

Everyone stands on z = 0 and looks along -Y. Angles round the body run from
the front (0) over their left side (+X, 90 degrees) to the back (180 degrees).
"""
import math

from mathutils import Vector, noise

from shapes.curves import blend, steps
from shapes.mesh import UV_SCALE, grid


class Wrap:
    """A surface wrapped round the body: a point for every (angle, height).

    table: {height: (half width, depth to the front, depth to the back)}
    grow:  metres added all round, so layers of clothes sit on each other
    folds: function (angle, height) -> metres outwards
    """

    def __init__(self, table, grow=0.0, folds=None, square=2.35):
        self.table, self.grow, self.folds, self.square = table, grow, folds, square

    def flat(self, angle, z):
        wide, front, back = blend(self.table, z)
        s, c = math.sin(angle), math.cos(angle)
        power = 2.0 / self.square
        depth = front if c > 0 else back
        return Vector(((wide + self.grow) * math.copysign(abs(s) ** power, s),
                       -(depth + self.grow) * math.copysign(abs(c) ** power, c), z))

    def normal(self, angle, z):
        e = 0.004
        along = self.flat(angle + e, z) - self.flat(angle - e, z)
        up = self.flat(angle, z + e) - self.flat(angle, z - e)
        return along.cross(up).normalized()

    def at(self, angle, z, out=0.0):
        if self.folds:
            out += self.folds(angle, z)
        return self.flat(angle, z) + self.normal(angle, z) * out


def cloth(bm, rows, slot, thickness, closed=False):
    """A grid with real thickness, so open edges look like cloth, not paper.

    Returns the points of its (outer side, inner side), so more cloth can be sewn to an edge.
    """
    outer = grid(bm, rows, slot, closed)
    faces = {f for row in outer for v in row for f in v.link_faces}
    for face in faces:
        face.normal_update()
    lining = []
    for row in outer:
        line = []
        for v in row:
            n = sum((f.normal for f in v.link_faces), Vector())
            line.append(v.co - (n.normalized() if n.length > 1e-6 else n) * thickness)
        lining.append(line)
    inner = grid(bm, [line[::-1] for line in lining], slot, closed)
    inner = [row[::-1] for row in inner]
    last, count = len(outer) - 1, len(outer[0])

    uv = bm.loops.layers.uv.active
    across = {v: out for rows_ in zip(outer, inner) for out, in_ in zip(*rows_) for v in (out, in_)}      # the outer point opposite

    def rim(a, b, c, d):
        """The narrow edge. It continues the texture of the outer side."""
        near = {v: next(lp[uv].uv.copy() for lp in v.link_loops) for v in {across[x] for x in (a, b, c, d)}}
        face = bm.faces.new((a, b, c, d))
        face.material_index = slot
        for loop in face.loops:
            start = near[across[loop.vert]]
            deep = 0.0 if across[loop.vert] is loop.vert else thickness / UV_SCALE
            loop[uv].uv = (start.x + deep, start.y + deep)
    for i in range(count - 1 + closed):
        j = (i + 1) % count
        rim(inner[0][i], inner[0][j], outer[0][j], outer[0][i])
        rim(outer[last][i], outer[last][j], inner[last][j], inner[last][i])
    if not closed:
        for r in range(last):
            rim(outer[r][0], outer[r + 1][0], inner[r + 1][0], inner[r][0])
            rim(inner[r][-1], inner[r + 1][-1], outer[r + 1][-1], outer[r][-1])
    return outer, inner


def patch(bm, wrap, slot, angles, heights, out, thickness):
    """A piece of cloth lying on a Wrap: pocket flap, tab. angles/heights = (from, to)."""
    cloth(bm, [[wrap.at(a, z, out) for a in steps(*angles, 6)] for z in steps(*heights, 4)], slot, thickness)


def crumple(point, size, amount):
    """Soft random unevenness, the same on every build."""
    return noise.noise(Vector(point) / size) * amount


def creases(point, size, amount):
    """Worn cloth: narrow raised ridges with flat cloth between them."""
    ridge = 1.0 - min(1.0, abs(noise.noise(Vector(point) / size)) * 4.0)
    return ridge * ridge * amount