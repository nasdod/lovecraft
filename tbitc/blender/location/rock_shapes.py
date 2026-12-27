"""Natural rock shapes: layered walls, rounded tunnels, uneven ground and ceilings, stones.

Generic builders only, no cave sizes: a layout file (path_hall.py) says where
things go. Everything is seeded, so every run gives the same shapes.
Units: metres. Every mesh keeps its origin at the world origin.
"""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector, noise


def smoothstep(a, b, x):
    """0 below a, 1 above b, a soft S-curve between."""
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3.0 - 2.0 * t)


def interpolate(points, x):
    """Read a line of (x, value) points at x; the ends stay constant."""
    if x <= points[0][0]:
        return points[0][1]
    for (xa, a), (xb, b) in zip(points, points[1:]):
        if x <= xb:
            return a + (b - a) * (x - xa) / (xb - xa)
    return points[-1][1]


def wobble(x, y, scale, seed=0.0):
    """Smooth random value, about -1 to 1, changing over `scale` metres."""
    return noise.noise(Vector((x / scale, y / scale, seed + 0.5)))


def finish(name, col, mat, bm, smooth=()):
    """bmesh -> object. Faces listed in `smooth` are shaded round, the rest flat."""
    for face in smooth:
        face.smooth = True
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.materials.append(mat)
    obj = bpy.data.objects.new(name, mesh)
    col.objects.link(obj)
    return obj


def layer_heights(seed, z0, z1, thin=0.5, thick=1.4, fixed=()):
    """Heights of the rock layers from z0 to z1, always including `fixed`."""
    rng = random.Random(seed)
    stops = sorted({z0, z1, *fixed})
    out = [z0]
    for a, b in zip(stops, stops[1:]):
        z = a
        while b - z > thick:
            z += rng.uniform(thin, thick)
            if b - z < thin:
                break
            out.append(z)
        out.append(b)
    return out


def strata_wall(name, col, mat, axis, stations, face, into, back, layers, bulge,
                rise=lambda s, z: 0.0, bevel=0.05):
    """A solid wall of horizontal layers, each one stepping in or out.

    axis      "x" or "y": the direction the wall runs in
    stations  positions along that axis, one column of points each
    face(s)   where the wall's room side starts; into = +1/-1 points into the room
    back(s)   the wall's hidden back side
    layers    heights from layer_heights()
    bulge(s, z, layer)  how far that spot sticks out into the room, in metres
    rise(s, z)  lifts a room-side point, so layers run crooked; the hidden back
              stays straight
    Openings are cut afterwards with carve().
    """
    rows = []                                   # (height, layer), two rows per layer
    for k, (a, b) in enumerate(zip(layers, layers[1:])):
        rows += [(a + (bevel if k else 0.0), k), (b - (bevel if k < len(layers) - 2 else 0.0), k)]

    def point(s, f, z):
        return (s, f, z) if axis == "x" else (f, s, z)

    bm = bmesh.new()

    def front_point(s, z, layer):
        return point(s, face(s) + into * bulge(s, z, layer), z + rise(s, z))

    front = [[bm.verts.new(front_point(s, z, k)) for z, k in rows] for s in stations]
    rear = [[bm.verts.new(point(s, back(s), z)) for z, k in rows] for s in stations]

    for i in range(len(stations) - 1):
        for j in range(len(rows) - 1):
            bm.faces.new((front[i][j], front[i + 1][j], front[i + 1][j + 1], front[i][j + 1]))
            bm.faces.new((rear[i][j], rear[i][j + 1], rear[i + 1][j + 1], rear[i + 1][j]))
        for j in (0, -1):                       # underside and top
            bm.faces.new((front[i][j], rear[i][j], rear[i + 1][j], front[i + 1][j]))
    for i in (0, -1):                           # both ends
        for j in range(len(rows) - 1):
            bm.faces.new((front[i][j], front[i][j + 1], rear[i][j + 1], rear[i][j]))
    return finish(name, col, mat, bm)


def curve(points, step):
    """A smooth line through the points, evenly spaced. Seen from above it bends softly
    (Catmull-Rom); heights go straight from point to point, so no floor bulges up at the ends."""
    ends = [points[0], *points, points[-1]]
    dense = []
    for a, b, c, d in zip(ends, ends[1:], ends[2:], ends[3:]):
        for i in range(40):
            t = i / 40
            x, y = (0.5 * (2 * q + (r - p) * t + (2 * p - 5 * q + 4 * r - s) * t * t
                           + (3 * q - p - 3 * r + s) * t ** 3) for p, q, r, s in zip(a[:2], b, c, d))
            dense.append((x, y, b[2] + (c[2] - b[2]) * t))
    dense.append(points[-1])
    reached = [0.0]                         # distance walked at each dense point
    for p, q in zip(dense, dense[1:]):
        reached.append(reached[-1] + math.dist(p, q))
    out, k = [], 0
    count = max(1, round(reached[-1] / step))
    for i in range(count + 1):
        while k < len(dense) - 1 and reached[k] < reached[-1] * i / count:
            k += 1
        out.append(dense[k])
    return out


def nearest(line, x, y):
    """Distance to the line seen from above, and the line's height there."""
    p = min(line, key=lambda q: (q[0] - x) ** 2 + (q[1] - y) ** 2)
    return math.hypot(p[0] - x, p[1] - y), p[2]


def strata_pillar(name, col, mat, outline, layers, bulge, bevel=0.05):
    """A free-standing block of rock layers around a closed outline.

    outline   (x, y, outward x, outward y) points going round it
    bulge(i, z, layer)  how far outline point i sticks out at that height"""
    rows = []
    for k, (a, b) in enumerate(zip(layers, layers[1:])):
        rows += [(a + bevel, k), (b - bevel, k)]
    bm = bmesh.new()
    loops = []
    for z, k in rows:
        loops.append([bm.verts.new((x + ox * bulge(i, z, k), y + oy * bulge(i, z, k), z))
                      for i, (x, y, ox, oy) in enumerate(outline)])
    n = len(outline)
    for low, high in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((low[i], low[j], high[j], high[i]))
    bm.faces.new(loops[0])
    bm.faces.new(loops[-1])
    return finish(name, col, mat, bm)


def cave_ring(seed, x, y, width, height, lean, base, points=15, rough=0.12):
    """One rounded, uneven cross-section of a tunnel that runs along Y.

    Widest at a third of its height, narrower at the ground and closing to a
    rounded top. lean pushes the top sideways (metres). base = depth of its
    flat bottom, hidden under the floor. Same seed = the same bumps along Y."""
    ring = [Vector((x - width * 0.4, y, base)), Vector((x + width * 0.4, y, base))]
    middle = height / 3.0
    for i in range(points):
        a = math.radians(-35.0 + 250.0 * i / (points - 1))
        # Low frequency gives each mouth its own outline, high frequency chips it.
        bump = 1.0 + rough * (1.6 * noise.noise(Vector((math.cos(a), math.sin(a), seed)))
                              + noise.noise(Vector((3.0 * math.cos(a), 3.0 * math.sin(a), seed + y))))
        z = middle + math.sin(a) * bump * (height - middle if a > 0.0 and math.sin(a) > 0.0 else middle)
        ring.append(Vector((x + math.cos(a) * bump * width / 2 + lean * max(0.0, z / height) ** 2, y, z)))
    return ring


def tunnel_rings(seed, points, sections, base=-0.4, rough=0.12, start=0.0):
    """Cross-sections along any winding line, for carve().

    points    floor points (x, y, z) along the tunnel's middle, evenly spaced
    sections  (distance, width, height, lean) stops; sizes change smoothly between
    start     distance along the tunnel at the first point"""
    points = [Vector(p) for p in points]
    rings, s = [], start
    for i, p in enumerate(points):
        ahead = points[min(i + 1, len(points) - 1)] - points[max(i - 1, 0)]
        side = Vector((-ahead.y, ahead.x, 0.0)).normalized()
        if i:
            s += (p - points[i - 1]).length
        width, height, lean = (interpolate([(stop[0], stop[k]) for stop in sections], s) for k in (1, 2, 3))
        flat = cave_ring(seed, 0.0, -s, width, height, lean, base, rough=rough)
        rings.append([p + side * q.x + Vector((0.0, 0.0, q.z)) for q in flat])
    return rings


def tube(bm, rings):
    """Join rings of equal length into a closed solid. Returns the rings' points."""
    loops = [[bm.verts.new(p) for p in ring] for ring in rings]
    n = len(loops[0])
    for a, b in zip(loops, loops[1:]):
        for i in range(n):
            j = (i + 1) % n
            bm.faces.new((a[i], a[j], b[j], b[i]))
    return loops


def cut(obj, cutter):
    """Take the cutter's shape out of obj for good, and delete the cutter."""
    knife = obj.modifiers.new("cut", "BOOLEAN")
    knife.operation, knife.solver, knife.object = "DIFFERENCE", "EXACT", cutter
    bpy.context.view_layer.update()
    result = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    old, cutter_mesh = obj.data, cutter.data
    if volume(old) - volume(result) < 0.01:
        raise RuntimeError(f"cut: nothing was taken out of {obj.name}")
    obj.modifiers.remove(knife)
    obj.data = result
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(cutter_mesh)
    bpy.data.meshes.remove(old)
    result.name = obj.name


def volume(mesh):
    """Cubic metres inside a closed mesh."""
    bm = bmesh.new()
    bm.from_mesh(mesh)
    result = bm.calc_volume()
    bm.free()
    return result


def carve(obj, rings):
    """Cut a tunnel through a finished solid."""
    bm = bmesh.new()
    loops = tube(bm, rings)
    for loop in (loops[0], loops[-1]):      # close the ends with a fan around the middle
        middle = bm.verts.new(sum((v.co for v in loop), Vector()) / len(loop))
        for a, b in zip(loop, loop[1:] + loop[:1]):
            bm.faces.new((a, b, middle))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    cut(obj, finish("carve_cutter", obj.users_collection[0], obj.data.materials[0], bm))


def wear_edges(obj, centre, reach, width):
    """Wear off the sharp outward corners within `reach` metres of a point."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.004)
    centre = Vector(centre)
    sharp = [e for e in bm.edges if e.is_manifold and e.calc_face_angle_signed() > math.radians(50.0)
             and all((v.co - centre).length < reach for v in e.verts)]
    bmesh.ops.bevel(bm, geom=sharp, offset=width, segments=2, profile=0.5, affect="EDGES", clamp_overlap=True)
    bm.to_mesh(obj.data)
    bm.free()


def tunnel(name, col, mat, rings, thickness):
    """A tunnel of rock around the given rings: open at the first, closed at the last."""
    outer = []
    for ring in rings:
        centre = sum(ring, Vector()) / len(ring)
        outer.append([p + (p - centre).normalized() * thickness for p in ring])
    step = (rings[-1][0] - rings[-2][0]).normalized() * thickness
    outer[-1] = [p + Vector((0.0, step.y, 0.0)) for p in outer[-1]]
    bm = bmesh.new()
    inside, outside = tube(bm, rings), tube(bm, outer)
    n = len(rings[0])
    for i in range(n):                          # the rim at the open end
        j = (i + 1) % n
        bm.faces.new((inside[0][i], inside[0][j], outside[0][j], outside[0][i]))
    bm.faces.new(inside[-1])
    bm.faces.new(outside[-1])
    return finish(name, col, mat, bm)


def uneven_slab(name, col, mat, xs, rows_at, height, flat, smooth=True):
    """A solid with one uneven side and one flat, hidden side: a floor when
    `flat` is below the surface, a ceiling when it is above.

    rows_at(x) gives the y positions across it (the same count for every x);
    height(x, y) the uneven surface; flat the height of the hidden side.
    smooth=False keeps the facets visible (rock instead of earth)."""
    bm = bmesh.new()
    top = [[bm.verts.new((x, y, height(x, y))) for y in rows_at(x)] for x in xs]
    nx, ny = len(top), len(top[0])
    surface = [bm.faces.new((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]))
               for i in range(nx - 1) for j in range(ny - 1)]
    rim = ([top[i][0] for i in range(nx)] + [top[-1][j] for j in range(1, ny)]
           + [top[i][-1] for i in range(nx - 2, -1, -1)] + [top[0][j] for j in range(ny - 2, 0, -1)])
    low = [bm.verts.new((v.co.x, v.co.y, flat)) for v in rim]
    for i in range(len(rim)):
        j = (i + 1) % len(rim)
        bm.faces.new((rim[i], rim[j], low[j], low[i]))
    bm.faces.new(low)
    return finish(name, col, mat, bm, smooth=surface if smooth else ())


def ground_patch(name, col, mat, x0, x1, y0, y1, step, inside, height, depth):
    """Uneven ground of any outline: a grid over x0..x1, y0..y1 that keeps only
    the squares whose middle is inside(x, y). `depth` = its thickness."""
    nx, ny = round((x1 - x0) / step), round((y1 - y0) / step)
    bm = bmesh.new()
    corners = {}

    def corner(i, j):
        if (i, j) not in corners:
            x, y = x0 + i * step, y0 + j * step
            z = height(x, y)
            corners[i, j] = bm.verts.new((x, y, z)), bm.verts.new((x, y, z - depth))
        return corners[i, j]

    kept = {(i, j) for i in range(nx) for j in range(ny)
            if inside(x0 + (i + 0.5) * step, y0 + (j + 0.5) * step)}
    surface = []
    for i, j in sorted(kept):
        around = [corner(i, j), corner(i + 1, j), corner(i + 1, j + 1), corner(i, j + 1)]
        surface.append(bm.faces.new([top for top, _ in around]))
        bm.faces.new([low for _, low in reversed(around)])
        for k, beyond in enumerate(((i, j - 1), (i + 1, j), (i, j + 1), (i - 1, j))):
            if beyond not in kept:                  # the outline: close the side
                (a, a_low), (b, b_low) = around[k], around[(k + 1) % 4]
                bm.faces.new((a, a_low, b_low, b))
    return finish(name, col, mat, bm, smooth=surface)


def hull(points):
    """The tightest convex shape around the points, nearly flat neighbours merged."""
    bm = bmesh.new()
    for p in points:
        bm.verts.new(p)
    made = bmesh.ops.convex_hull(bm, input=bm.verts[:])
    unused = {v for v in made["geom_interior"] + made["geom_unused"] if isinstance(v, bmesh.types.BMVert)}
    bmesh.ops.delete(bm, geom=list(unused), context="VERTS")
    bmesh.ops.dissolve_limit(bm, angle_limit=math.radians(8.0), verts=bm.verts[:], edges=bm.edges[:])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def worn(points, width):
    """The hull of the points with every edge and corner worn off by about `width`:
    pull the corners in, then push each one back out along every face it touches."""
    sharp = hull(points)
    out = []
    for v in sharp.verts:
        inner = v.co - v.co.normalized() * width * 1.7
        out += [inner + face.normal * width for face in v.link_faces]
    sharp.free()
    return hull(out)


def stones(name, col, mat, places, chips=3, flatness=0.6, wear=0.08, tilt=0.0):
    """Many worn, angular stones in one mesh. places = (x, y, z of the ground, size).
    Each is a crooked block (8 corners) with `chips` extra points that break its faces.
    wear = how much of every edge is worn off, as a share of the stone's size.
    tilt = how far a stone may lean over, in degrees."""
    rng = random.Random(name)
    whole = bmesh.new()
    for x, y, z, size in places:
        stretch = rng.uniform(0.6, 0.9)
        block = [Vector((a, b, c)) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]
        points = [Vector([v * rng.uniform(0.4, 1.0) for v in corner]) for corner in block]
        points += [Vector([rng.gauss(0.0, 1.0) for _ in range(3)]).normalized() * 1.1 for _ in range(chips)]
        bm = worn([Vector((p.x, p.y * stretch, p.z * flatness)) * size / 2 for p in points], size * wear)
        bm.transform(Matrix.Translation((x, y, z + size * flatness * 0.15))      # partly buried
                     @ Matrix.Rotation(rng.uniform(0.0, math.tau), 4, "Z")
                     @ Matrix.Rotation(math.radians(rng.uniform(-tilt, tilt)) if tilt else 0.0, 4, "X"))
        one = bpy.data.meshes.new("one_stone")
        bm.to_mesh(one)
        bm.free()
        whole.from_mesh(one)                    # adds this stone to the ones before it
        bpy.data.meshes.remove(one)
    return finish(name, col, mat, whole)