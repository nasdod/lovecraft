"""Start a mesh, fill it with faces, finish it as an object.

The base of every other shape file. Faces are added to an open bmesh, so one
object can be put together from several parts with different materials.
UVs are in real size (UV_SCALE = metres per texture tile), so one texture has
the same grain on every part.
"""
import math

import bmesh
import bpy
from mathutils import Vector

UV_SCALE = 0.10                        # one texture tile covers 10 cm
KEPT_NORMAL = "kept_normal"            # points of a cut skin remember the whole skin's normal here


def new_bmesh():
    bm = bmesh.new()
    bm.loops.layers.uv.new("UVMap")
    return bm


def skin(bm, rows, slot, us, vs):
    """Faces between rows of points. A row with one vertex is a tip (fan).

    us has one more entry than a row has points: the ring closes on itself but
    the texture must not. Returns the faces of each band, in order.
    """
    uv = bm.loops.layers.uv.active
    sides = len(us) - 1
    bands = []
    for r in range(len(rows) - 1):
        low, high = rows[r], rows[r + 1]
        band = []
        for i in range(sides):
            j = (i + 1) % sides
            corners = []
            if len(low) == 1:
                corners.append((low[0], (us[i] + us[i + 1]) / 2, vs[r]))
            else:
                corners += [(low[i], us[i], vs[r]), (low[j], us[i + 1], vs[r])]
            if len(high) == 1:
                corners.append((high[0], (us[i] + us[i + 1]) / 2, vs[r + 1]))
            else:
                corners += [(high[j], us[i + 1], vs[r + 1]), (high[i], us[i], vs[r + 1])]
            face = bm.faces.new([c[0] for c in corners])
            face.material_index = slot
            for loop, (_, u, v) in zip(face.loops, corners):
                loop[uv].uv = (u, v)
            band.append(face)
        bands.append(band)
    return bands


def grid(bm, rows, slot, closed=False):
    """Faces between rows of points (lowest row first, angles growing: faces out)."""
    uv = bm.loops.layers.uv.active
    rows = [[Vector(p) for p in row] for row in rows]
    count = len(rows[0])
    verts = [[bm.verts.new(p) for p in row] for row in rows]
    middle = rows[len(rows) // 2]
    us = [0.0]
    for i in range(count - 1 + closed):
        us.append(us[-1] + (middle[(i + 1) % count] - middle[i]).length / UV_SCALE)
    vs = [0.0]
    for r in range(len(rows) - 1):
        vs.append(vs[-1] + (rows[r + 1][count // 2] - rows[r][count // 2]).length / UV_SCALE)
    for r in range(len(rows) - 1):
        for i in range(count - 1 + closed):
            j = (i + 1) % count
            face = bm.faces.new((verts[r][i], verts[r][j], verts[r + 1][j], verts[r + 1][i]))
            face.material_index = slot
            for loop, (u, v) in zip(face.loops, ((us[i], vs[r]), (us[i + 1], vs[r]),
                                                 (us[i + 1], vs[r + 1]), (us[i], vs[r + 1]))):
                loop[uv].uv = (u, v)
    return verts


def lay_texture(bm, verts, middle):
    """UVs in real lengths, measured along each row from the column `middle`, for what grid() returned.

    Rows may get short, as towards the toe of a boot, and the grain keeps its size there.
    """
    uv = bm.loops.layers.uv.active
    place, along = {}, 0.0
    for r, row in enumerate(verts):
        along += (row[middle].co - verts[r - 1][middle].co).length if r else 0.0
        place[row[middle]] = (0.0, along)
        for way in (1, -1):
            far, i = 0.0, middle
            while 0 <= i + way < len(row):
                far += (row[i + way].co - row[i].co).length
                i += way
                place[row[i]] = (way * far, along)
    for face in {f for row in verts for v in row for f in v.link_faces}:
        if all(v in place for v in face.verts):
            for loop in face.loops:
                loop[uv].uv = [d / UV_SCALE for d in place[loop.vert]]


def _use_kept_normals(mesh):
    """Parts from flesh.split() are shaded like the whole skin. Other meshes stay as they are."""
    kept = mesh.attributes.get(KEPT_NORMAL)
    if kept is None:
        return
    normals = [tuple(item.vector) for item in kept.data]                      # zero = Blender works it out
    mesh.attributes.remove(kept)
    mesh.normals_split_custom_set_from_vertices(normals)


def finish(bm, name, col, mats, lift=0.0, sharp_angle=40.0):
    """Turn the bmesh into an object: smooth shading, hard edges kept crisp.

    lift moves the geometry along Z, not the object, so the origin (the point it
    turns around in Unreal) stays at the world origin.
    """
    bmesh.ops.translate(bm, vec=(0.0, 0.0, lift), verts=bm.verts)
    bm.normal_update()
    limit = math.radians(sharp_angle)
    for face in bm.faces:
        face.smooth = True
    for edge in bm.edges:
        edge.smooth = len(edge.link_faces) == 2 and edge.calc_face_angle(0.0) < limit
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    _use_kept_normals(mesh)
    for mat in mats:
        mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj