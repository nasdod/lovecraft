"""Hard things: turned (lathe) parts, bars and wire, slots and dents.

For metal, glass, wood, bone, buttons. The material is only a slot number here.
"""
import math

import bmesh
from mathutils import Vector

from shapes.mesh import UV_SCALE, skin


def lathe(bm, profile, slot, segments=32):
    """Turn a (radius, z) profile around the Z axis.

    Trace the profile from the bottom centre outwards, up, and back in, so the
    faces point outwards. Radius 0 closes the shape. Returns faces per band.
    """
    rows, vs, length = [], [], 0.0
    for k, (r, z) in enumerate(profile):
        if k:
            length += math.dist(profile[k - 1], (r, z))
        vs.append(length / UV_SCALE)
        if r <= 0.0:
            rows.append([bm.verts.new((0.0, 0.0, z))])
        else:
            rows.append([bm.verts.new((r * math.cos(a), r * math.sin(a), z))
                         for a in (2 * math.pi * i / segments for i in range(segments))])
    around = 2 * math.pi * max(r for r, _ in profile) / UV_SCALE
    return skin(bm, rows, slot, [around * i / segments for i in range(segments + 1)], vs)


def rod(bm, points, radius, slot, sides=10, closed=False):
    """A round bar along a path: wires, handles, knobs.

    radius is one number, or one per point (a thicker grip, a wheel on an axle).
    closed=True joins the last point to the first (a ring). Keep 10 sides or more:
    with fewer, finish() sees hard edges and the bar looks faceted.
    """
    pts = [Vector(p) for p in points]
    n = len(pts)
    radii = list(radius) if isinstance(radius, (list, tuple)) else [radius] * n

    def direction(i):
        before = pts[i - 1] if closed or i > 0 else pts[i]
        after = pts[(i + 1) % n] if closed or i < n - 1 else pts[i]
        return (after - before).normalized()

    heading = direction(0)
    side = heading.orthogonal().normalized()
    rows, vs, length = [], [], 0.0
    for i, p in enumerate(pts):
        new = direction(i)
        side = (heading.rotation_difference(new) @ side).normalized()  # carry the frame along: no twisting
        heading = new
        up = heading.cross(side)
        if i:
            length += (p - pts[i - 1]).length
        vs.append(length / UV_SCALE)
        rows.append([bm.verts.new(p + radii[i] * (math.cos(a) * side + math.sin(a) * up))
                     for a in (2 * math.pi * k / sides for k in range(sides))])
    around = 2 * math.pi * max(radii) / UV_SCALE
    us = [around * k / sides for k in range(sides + 1)]
    if closed:
        rows.append(rows[0])
        vs.append((length + (pts[0] - pts[-1]).length) / UV_SCALE)
    else:
        rows.insert(0, [bm.verts.new(pts[0])])
        rows.append([bm.verts.new(pts[-1])])
        vs = [vs[0] - radii[0] / UV_SCALE, *vs, vs[-1] + radii[-1] / UV_SCALE]
    skin(bm, rows, slot, us, vs)


def ring(bm, radius, z, thickness, slot, segments=32, sides=10):
    """A closed wire hoop around the Z axis."""
    points = [(radius * math.cos(a), radius * math.sin(a), z)
              for a in (2 * math.pi * i / segments for i in range(segments))]
    rod(bm, points, thickness, slot, sides=sides, closed=True)


def recess(faces, bm, border, depth):
    """Press single faces inwards: vent slots, panel marks."""
    bm.normal_update()                 # new faces have no direction yet, and inset needs one
    bmesh.ops.inset_individual(bm, faces=faces, thickness=border, depth=-depth)


def dent(bm, centre, radius, depth):
    """Push the surface near `centre` towards the Z axis, fading to nothing at `radius`."""
    centre = Vector(centre)
    for v in bm.verts:
        near = 1.0 - (v.co - centre).length / radius
        if near > 0.0:
            inward = Vector((-v.co.x, -v.co.y, 0.0)).normalized()
            v.co += inward * depth * near * near * (3 - 2 * near)