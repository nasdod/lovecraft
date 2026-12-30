"""Soft round things: limbs, balls, and parts melted together into one skin.

limb() also makes sleeves and trouser legs: give it a thickness.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from shapes.cloth import cloth
from shapes.mesh import KEPT_NORMAL, UV_SCALE, grid



def limb(bm, path, width, slot, front, sides=20, folds=None, thickness=0.0, cap=False):
    """A tube along a path: sleeve, trouser leg, finger.

    width(t) -> radius or (radius sideways, radius front to back), t from 0 to 1.
    front = the direction that counts as angle 0. folds(t, angle) -> metres out.
    """
    lengths = [0.0]
    for a, b in zip(path, path[1:]):
        lengths.append(lengths[-1] + (b - a).length)
    rows = []
    for i, p in enumerate(path):
        t = lengths[i] / lengths[-1]
        heading = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        ahead = (Vector(front) - heading * heading.dot(Vector(front))).normalized()
        side = heading.cross(ahead)
        w = width(t)
        wide, deep = w if isinstance(w, tuple) else (w, w)
        row = []
        for k in range(sides):
            a = 2 * math.pi * k / sides
            more = folds(t, a) if folds else 0.0
            row.append(p + ahead * (deep + more) * math.cos(a) + side * (wide + more) * math.sin(a))
        rows.append(row)
    if cap:
        rows = [[path[0]] * sides, *rows, [path[-1]] * sides]
    if thickness:
        cloth(bm, [row[::-1] for row in rows], slot, thickness, closed=True)
    else:
        grid(bm, [row[::-1] for row in rows], slot, closed=True)


def ball(bm, centre, radii, segments=20):
    r = radii if isinstance(radii, (tuple, list)) else (radii,) * 3
    made = bmesh.ops.create_uvsphere(bm, u_segments=segments, v_segments=segments // 2, radius=1.0)
    for v in made["verts"]:
        v.co = Vector(centre) + Vector((v.co.x * r[0], v.co.y * r[1], v.co.z * r[2]))
    return made["verts"]


def melt(bm, voxel, smooth, faces):
    """Fuse overlapping parts into one soft skin, then thin it out to about `faces` triangles."""
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)
    mesh = bpy.data.meshes.new("melt")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new("melt", mesh)
    bpy.context.scene.collection.objects.link(obj)
    remesh = obj.modifiers.new("remesh", "REMESH")
    remesh.mode, remesh.voxel_size = "VOXEL", voxel
    soft = obj.modifiers.new("smooth", "SMOOTH")
    soft.factor, soft.iterations = 0.5, smooth

    def result():
        return bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    dense = result()
    dense.calc_loop_triangles()
    thin = obj.modifiers.new("thin", "DECIMATE")
    thin.ratio = min(1.0, faces / len(dense.loop_triangles))
    out = bmesh.new()
    out.from_mesh(result())
    bpy.data.objects.remove(obj)
    uv = out.loops.layers.uv.new("UVMap")
    for face in out.faces:
        for loop in face.loops:
            co = loop.vert.co
            loop[uv].uv = ((co.x + co.y) / UV_SCALE, co.z / UV_SCALE)
    return out

def add_rows(bm, heights):
    """Rows of points at these heights. melt() leaves long thin triangles on smooth
    parts, and those fold sharply where a joint bends or turns the skin."""
    for height in heights:
        everything = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=everything, dist=0.0002, plane_co=(0, 0, height), plane_no=(0, 0, 1))
    bmesh.ops.triangulate(bm, faces=bm.faces[:])

def split(bm, height):
    """Cut one skin level at `height` into two parts: (above, below).

    Both parts get the same points along the cut and remember the normals of the
    whole skin, so light runs across the cut as if it weren't there.
    """
    everything = bm.verts[:] + bm.edges[:] + bm.faces[:]
    bmesh.ops.bisect_plane(bm, geom=everything, dist=0.0002, plane_co=(0, 0, height), plane_no=(0, 0, 1))
    bm.normal_update()
    kept = bm.verts.layers.float_vector.new(KEPT_NORMAL)
    for v in bm.verts:
        v[kept] = v.normal
    above, below = bm, bm.copy()
    for part, side in ((above, 1), (below, -1)):
        other = [f for f in part.faces if (f.calc_center_median().z - height) * side < 0]
        bmesh.ops.delete(part, geom=other, context="FACES")
    return above, below


def close_top(bm, height, depth=0.010):
    """Close the open end that split() left at `height` with a shallow funnel.

    It has its own points, so the skin around it keeps its shading.
    """
    uv = bm.loops.layers.uv.active
    rim = [e for e in bm.edges if e.is_boundary and all(abs(v.co.z - height) < 0.001 for v in e.verts)]
    ends = {v: bm.verts.new(v.co) for v in {v for e in rim for v in e.verts}}
    middle = bm.verts.new(sum((v.co for v in ends), Vector()) / len(ends) - Vector((0, 0, depth)))
    for edge in rim:
        face = bm.faces.new((*(ends[v] for v in edge.verts), middle))
        face.normal_update()
        if face.normal.z < 0:
            face.normal_flip()
        for loop in face.loops:
            loop[uv].uv = (loop.vert.co.x / UV_SCALE, loop.vert.co.y / UV_SCALE)