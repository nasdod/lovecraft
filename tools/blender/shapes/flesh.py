"""Soft round things: limbs, balls, and parts melted together into one skin.

limb() also makes sleeves and trouser legs: give it a thickness.
"""
import math

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from shapes.cloth import cloth
from shapes.curves import steps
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


def _wrap_texture(bm):
    """UVs in real size, laid on each face from the side it looks at, so a weave is not stretched."""
    uv = bm.loops.layers.uv.new("UVMap")
    bm.normal_update()
    for face in bm.faces:
        x, y, z = face.normal
        for loop in face.loops:
            co = loop.vert.co
            if abs(z) > max(abs(x), abs(y)):
                flat = co.x, math.copysign(1, z) * co.y
            elif abs(x) > abs(y):
                flat = math.copysign(1, x) * co.y, co.z
            else:
                flat = -math.copysign(1, y) * co.x, co.z
            loop[uv].uv = (flat[0] / UV_SCALE, flat[1] / UV_SCALE)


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
    _wrap_texture(out)
    return out

def open_end(bm, path, thickness=0.004, trim=0.006, deep=0.10):
    """Turn the closed end of a melted limb into a hem: cut it level and give it a lining, `deep` metres up.

    path: the middle of the limb, its end last. The lining follows the inside of the folds.
    """
    path = [Vector(p) for p in path]
    end, down = path[-1], (path[-1] - path[-2]).normalized()
    level = end - down * trim

    def beyond(face):
        return (face.calc_center_median() - level).dot(down) > 0
    part = [f for f in bm.faces if abs((f.calc_center_median() - level).dot(down)) < 0.03]
    part += list({x for f in part for x in (*f.verts, *f.edges)})
    bmesh.ops.bisect_plane(bm, geom=part, dist=0.0002, plane_co=level, plane_no=down)
    found = [min(filter(beyond, bm.faces), key=lambda f: (f.calc_center_median() - end).length)]
    cap = set(found)                                                          # only this limb, not the other leg
    while found:
        for face in {f for e in found.pop().edges for f in e.link_faces} - cap:
            if beyond(face):
                cap.add(face)
                found.append(face)
    rim = {e for f in cap for e in f.edges if any(x not in cap for x in e.link_faces)}
    bmesh.ops.delete(bm, geom=list(cap), context="FACES")
    bm.normal_update()
    inside = BVHTree.FromBMesh(bm)
    ring = [next(iter(rim)).verts[0]]
    while rim:                                                                # the points of the hem in order
        edge = next(e for e in ring[-1].link_edges if e in rim)
        rim.remove(edge)
        ring.append(edge.other_vert(ring[-1]))
    ring.pop()
    lengths = [0.0]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        lengths.append(lengths[-1] + (b.co - a.co).length)
    rows, ups = [ring], [0.0]
    for up in (0.0, *steps(0.012, deep, 8)):
        left, i = up, len(path) - 1
        while i > 1 and left > (path[i] - path[i - 1]).length:
            left, i = left - (path[i] - path[i - 1]).length, i - 1
        middle = level + (path[i].lerp(path[i - 1], left / (path[i] - path[i - 1]).length) - end)
        row = []
        for v in ring:
            way = v.co - level
            way = (way - down * way.dot(down)).normalized()
            free = [hit[3] for lift in (-0.006, 0.0, 0.006) if up for hit in [inside.ray_cast(middle + down * lift, way)] if hit[3]]
            row.append(bm.verts.new(middle + way * (min(free) - thickness * 1.5 if free else (v.co - level).length - thickness)))
        rows.append(row)
        ups.append(up + thickness)
    uv = bm.loops.layers.uv.active
    slot = ring[0].link_faces[0].material_index
    same_way = any(lp.link_loop_next.vert is ring[1] for lp in ring[0].link_loops)
    count = len(ring)
    for (low, h), (high, k) in zip(zip(rows, ups), zip(rows[1:], ups[1:])):
        for i in range(count):
            j = (i + 1) % count
            corners = [(low[j], lengths[i + 1], h), (low[i], lengths[i], h), (high[i], lengths[i], k), (high[j], lengths[i + 1], k)]
            face = bm.faces.new([c[0] for c in (corners if same_way else corners[::-1])])
            face.material_index = slot
            for loop in face.loops:
                loop[uv].uv = next((u / UV_SCALE, v / UV_SCALE) for x, u, v in corners if x is loop.vert)
    lid = bm.faces.new(rows[-1][::-1] if same_way else rows[-1])               # far up, behind the boot
    lid.material_index = slot
    bmesh.ops.triangulate(bm, faces=[lid])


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