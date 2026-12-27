"""Building blocks for the cave blockout: boxes, slabs, ribbons, rock walls,
walls with openings, dead-end tunnels, cameras.

Only geometry helpers live here; the cave's layout and sizes are in
patch_blockout.py, which imports this file. Every mesh keeps its origin at
the world origin, so pieces land in place in Unreal.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def box(name, col, mat, x0, x1, y0, y1, z0, z1, tilt=None, angle=0.0):
    """Box given by its min/max corners, origin at world origin.

    tilt=(axis, ref, slope) shears it so z rises by `slope` metres per metre
    along `axis` ("x" or "y"), counted from `ref`. Used for sloping passages.
    angle turns it around its own vertical centre line (degrees, CCW from above).
    """
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    centre = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2))
    scale = Matrix.Diagonal((x1 - x0, y1 - y0, z1 - z0, 1.0))
    bmesh.ops.transform(bm, matrix=Matrix.Translation(centre) @ scale, verts=bm.verts)
    if tilt:
        axis, ref, slope = tilt
        i = "xy".index(axis)
        for v in bm.verts:
            v.co.z += slope * (v.co[i] - ref)
    if angle:
        pivot = Matrix.Translation(centre)
        spin = pivot @ Matrix.Rotation(math.radians(angle), 4, "Z") @ pivot.inverted()
        bmesh.ops.transform(bm, matrix=spin, verts=bm.verts)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def mesh_object(name, col, mat, bm):
    """Turn a bmesh into an object (origin at world origin), normals outward."""
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def slab(name, col, mat, outline, z0, z1):
    """A flat solid from a 2D outline (x, y points, any concave shape)."""
    bm = bmesh.new()
    low = [bm.verts.new((x, y, z0)) for x, y in outline]
    high = [bm.verts.new((x, y, z1)) for x, y in outline]
    bm.faces.new(low)
    bm.faces.new(high)
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((low[i], low[j], high[j], high[i]))
    return mesh_object(name, col, mat, bm)


def offset_line(points, dist):
    """The polyline moved `dist` to its left (negative = right), mitred at bends."""
    pts = [Vector((x, y)) for x, y in points]
    lefts = []
    for a, b in zip(pts, pts[1:]):
        d = (b - a).normalized()
        lefts.append(Vector((-d.y, d.x)))
    out = []
    for i, p in enumerate(pts):
        if i == 0:
            m = lefts[0]
        elif i == len(pts) - 1:
            m = lefts[-1]
        else:
            m = (lefts[i - 1] + lefts[i]).normalized()
            m = m / m.dot(lefts[i])
        q = p + m * dist
        out.append((q.x, q.y))
    return out


def ribbon(name, col, mat, points, left, right, z0, z1):
    """A strip following a polyline, from `right` metres on its right to
    `left` metres on its left, z0..z1 high."""
    outline = offset_line(points, left) + offset_line(points, -right)[::-1]
    return slab(name, col, mat, outline, z0, z1)


def rock_wall(name, col, mat, axis, s0, s1, f_room, f_back, z0, z1,
              amplitude, spacing, rows, flat_ends=True):
    """A wall along `axis` from s0 to s1, from its room face (f_room) back to
    f_back. The room face is a grid of bumps pushed up to `amplitude` metres
    into the room, one bump every `spacing` metres, `rows` rows high. Ends stay flat so openings and corners keep clean edges."""
    rng = random.Random(name)                # same name -> same bumps every run
    into = 1.0 if f_room > f_back else -1.0  # the room lies on the far side from the back
    cols = max(1, round((s1 - s0) / spacing))
    ss = [s0 + (s1 - s0) * i / cols for i in range(cols + 1)]
    zs = [z0 + (z1 - z0) * j / (rows - 1) for j in range(rows)]

    def co(s, f, z):
        return (s, f, z) if axis == "x" else (f, s, z)

    bm = bmesh.new()
    front, back = [], []
    for i, s in enumerate(ss):
        fr, bk = [], []
        for z in zs:
            edge = flat_ends and i in (0, cols)
            off = 0.0 if edge else rng.uniform(0.0, amplitude)
            fr.append(bm.verts.new(co(s, f_room + into * off, z)))
            bk.append(bm.verts.new(co(s, f_back, z)))
        front.append(fr)
        back.append(bk)
    last_i, last_j = cols, rows - 1
    for i in range(cols):
        for j in range(last_j):
            bm.faces.new((front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1]))
            bm.faces.new((back[i][j], back[i][j + 1], back[i + 1][j + 1], back[i + 1][j]))
        bm.faces.new((front[i][0], back[i][0], back[i + 1][0], front[i + 1][0]))
        bm.faces.new((front[i][last_j], front[i + 1][last_j], back[i + 1][last_j], back[i][last_j]))
    for i in (0, last_i):
        for j in range(last_j):
            bm.faces.new((front[i][j], front[i][j + 1], back[i][j + 1], back[i][j]))
    return mesh_object(name, col, mat, bm)


def wall_with_openings(name, col, mat, axis, s0, s1, f0, f1, z0, z1, centres, gap,
                       room=None, rock=None):
    """A wall running along `axis` from s0 to s1, f0..f1 thick, with openings
    of size gap=(width, height) at `centres`.
    room = f0 or f1: which face looks into the room; with rock={amplitude,
    spacing, rows} that face gets rock bumps, otherwise the parts are boxes."""
    gw, gh = gap[0] / 2, gap[1]

    def piece(suffix, a0, a1, b0, b1):
        if axis == "x":
            box(f"{name}_{suffix}", col, mat, a0, a1, f0, f1, b0, b1)
        else:
            box(f"{name}_{suffix}", col, mat, f0, f1, a0, a1, b0, b1)

    edges = [s0] + [e for c in sorted(centres) for e in (c - gw, c + gw)] + [s1]
    for i in range(0, len(edges), 2):
        if room is None or rock is None:
            piece(f"Part{i // 2 + 1}", edges[i], edges[i + 1], z0, z1)
        else:
            back = f1 if room == f0 else f0
            rock_wall(f"{name}_Part{i // 2 + 1}", col, mat, axis, edges[i], edges[i + 1],
                      room, back, z0, z1, **rock)
    for i, c in enumerate(sorted(centres), start=1):
        if room is None or rock is None:
            piece(f"Lintel{i}", c - gw, c + gw, z0 + gh, z1)
        else:
            back = f1 if room == f0 else f0
            rock_lintel(f"{name}_Lintel{i}", col, mat, axis, c - gw, c + gw,
                        room, back, z0 + gh, z1, rock)


def rock_lintel(name, col, mat, axis, s0, s1, f_room, f_back, z0, z1, rock):
    """The rock above an opening: like rock_wall, but split in two across its
    width so the middle can bulge while both ends stay flat against the walls."""
    return rock_wall(name, col, mat, axis, s0, s1, f_room, f_back, z0, z1,
                     **dict(rock, spacing=(s1 - s0) / 2))


def dead_end(name, col, rock, floor, axis, sign, start, centre, z, gap, wall, length,
             ceiling_from_wall=True):
    """A short flat tunnel that ends in rock.

    It starts at the room-side face of a wall (`start` on `axis`) and runs
    away from the room (`sign` +1 or -1). `centre` is its centre on the other
    axis, `z` its floor. gap=(width, height) is its inside size, `wall` the
    slab thickness, `length` how far it goes past the wall it starts in.
    Walls start behind the wall slab so nothing overlaps.
    Set ceiling_from_wall=False where there is no lintel above the opening.
    """
    w, h, t, end = gap[0] / 2, gap[1], wall, wall + length

    def piece(suffix, mat, d0, d1, c0, c1, b0, b1):
        a0, a1 = sorted((start + sign * d0, start + sign * d1))
        if axis == "y":
            box(f"{name}_{suffix}", col, mat, c0, c1, a0, a1, b0, b1)
        else:
            box(f"{name}_{suffix}", col, mat, a0, a1, c0, c1, b0, b1)

    c = centre
    piece("Floor", floor, 0, end, c - w, c + w, z - t, z)
    piece("Ceiling", rock, t if ceiling_from_wall else 0, end, c - w, c + w, z + h, z + h + t)
    piece("WallA", rock, t, end, c - w - t, c - w, z, z + h)
    piece("WallB", rock, t, end, c + w, c + w + t, z, z + h)
    piece("End", rock, end, end + t, c - w - t, c + w + t, z, z + h)


def add_camera(name, col, location, rotation_deg, lens=24.0):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    cam = bpy.data.objects.new(name, data)
    cam.location = location
    cam.rotation_euler = [math.radians(r) for r in rotation_deg]
    col.objects.link(cam)
    return cam