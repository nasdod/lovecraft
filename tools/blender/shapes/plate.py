"""Flat things cut out by an outline: gun frames, keys, blades, hinges, brackets.

The outline is drawn in the XZ plane as (x, z) points and gets a thickness along
Y. Edges are broken or rounded, holes are allowed. The material is only a slot number.
"""
import math

import bpy
from mathutils import Vector

from shapes.mesh import UV_SCALE


def soften(points, corner=50.0, per_part=3):
    """A soft closed curve through the points. Turns sharper than `corner` degrees stay sharp."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    ways = [pts[(i + 1) % n] - pts[i] for i in range(n)]                      # ways[i] leads from point i to the next
    sharp = [ways[i - 1].angle(ways[i], 0.0) > math.radians(corner) for i in range(n)]
    out = []
    for i in range(n):
        j = (i + 1) % n
        if sharp[i] and sharp[j]:
            out.append(pts[i])
            continue
        long = ways[i].length                                                 # the longer neighbour decides: straights stay straight
        leave = (ways[i] if sharp[i] else ways[i - 1] * ways[i - 1].length + ways[i] * long).normalized()
        arrive = (ways[i] if sharp[j] else ways[i] * long + ways[j] * ways[j].length).normalized()
        for k in range(per_part):
            t = k / per_part
            out.append((2 * t**3 - 3 * t**2 + 1) * pts[i] + (t**3 - 2 * t**2 + t) * long * leave
                       + (3 * t**2 - 2 * t**3) * pts[j] + (t**3 - t**2) * long * arrive)
    return out


def _cut(outlines, thickness, bevel, rounded):
    """Let Blender's 2D curves do the filling and the rounded edges. Returns points and faces."""
    curve = bpy.data.curves.new("plate", "CURVE")
    curve.dimensions, curve.fill_mode = "2D", "BOTH"
    curve.extrude, curve.bevel_depth = thickness / 2 - bevel, bevel
    curve.offset, curve.bevel_resolution = -bevel, 1 if rounded else 0
    for outline in outlines:
        spline = curve.splines.new("POLY")
        spline.points.add(len(outline) - 1)
        spline.use_cyclic_u = True
        for point, (x, z) in zip(spline.points, outline):
            point.co = (x, z, 0.0, 1.0)
    obj = bpy.data.objects.new("plate", curve)
    bpy.context.scene.collection.objects.link(obj)
    mesh = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    points = [Vector((v.co.x, -v.co.z, v.co.y)) for v in mesh.vertices]      # the drawing stands up
    faces = [tuple(p.vertices) for p in mesh.polygons]
    bpy.data.objects.remove(obj)
    bpy.data.curves.remove(curve)
    return points, faces


def plate(bm, outline, thickness, slot, bevel=0.0005, y=0.0, holes=(), corner=50.0, rounded=False):
    """Cut a plate along the outline, its middle at y. Returns the new points.

    The edge gets a crisp chamfer of `bevel`; rounded=True makes it soft, for narrow things.
    """
    points, faces = _cut([soften(o, corner) for o in (outline, *holes)], thickness, bevel, rounded)
    uv = bm.loops.layers.uv.active
    found, verts = {}, []
    for p in points:                                                          # Blender leaves the front, rim and back loose
        key = tuple(round(c * 1e6) for c in p)
        if key not in found:
            found[key] = bm.verts.new(p + Vector((0.0, y, 0.0)))
        verts.append(found[key])
    for corners in faces:
        ring = list(dict.fromkeys(verts[i] for i in corners))
        if len(ring) < 3 or bm.faces.get(ring):
            continue
        face = bm.faces.new(ring)
        face.material_index = slot
        face.normal_update()
        flat = abs(face.normal.y) > 0.7
        for loop in face.loops:
            co = loop.vert.co
            side = co.x if flat or abs(face.normal.z) > abs(face.normal.x) else co.z
            loop[uv].uv = (side / UV_SCALE, (co.z if flat else co.y) / UV_SCALE)
    return list(found.values())