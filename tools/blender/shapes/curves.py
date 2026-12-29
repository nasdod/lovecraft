"""Numbers and curves: smooth tables, even steps, bumps, soft paths. No meshes here."""
import math

from mathutils import Vector


def blend(table, x):
    """A smooth curve through {x: value} or {x: (values...)}; flat beyond its ends."""
    xs = sorted(table)
    rows = [table[k] if isinstance(table[k], (tuple, list)) else (table[k],) for k in xs]
    if x <= xs[0]:
        out = rows[0]
    elif x >= xs[-1]:
        out = rows[-1]
    else:
        i = next(k for k in range(len(xs) - 1) if x <= xs[k + 1])
        h = xs[i + 1] - xs[i]
        t = (x - xs[i]) / h

        def slope(k, c):
            a, b = max(k - 1, 0), min(k + 1, len(xs) - 1)
            return (rows[b][c] - rows[a][c]) / (xs[b] - xs[a])
        out = [(2 * t**3 - 3 * t**2 + 1) * rows[i][c] + (t**3 - 2 * t**2 + t) * h * slope(i, c)
               + (3 * t**2 - 2 * t**3) * rows[i + 1][c] + (t**3 - t**2) * h * slope(i + 1, c)
               for c in range(len(rows[0]))]
    return out[0] if not isinstance(table[xs[0]], (tuple, list)) else tuple(out)


def steps(a, b, n):
    return [a + (b - a) * i / (n - 1) for i in range(n)]


def bump(x, centre, width):
    return math.exp(-((x - centre) / width) ** 2)


def smooth_path(points, per_part=8):
    """A soft curve through the points (Catmull-Rom)."""
    pts = [Vector(p) for p in points]
    pts = [2 * pts[0] - pts[1], *pts, 2 * pts[-1] - pts[-2]]
    out = []
    for i in range(1, len(pts) - 2):
        a, b, c, d = pts[i - 1:i + 3]
        for k in range(per_part):
            t = k / per_part
            out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t**2 + (3 * b - a - 3 * c + d) * t**3))
    return [*out, pts[-2]]