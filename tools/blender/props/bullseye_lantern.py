"""A railway signal lamp with a round lens, about 1900: its light goes one way. Shared by all stories.

A story makes its own small file that calls build() and saves the result.
Four meshes, because each one behaves differently in Unreal:
  SM_<name>_Body    metal: body, fluted chimney, back handle, reflector, burner
  SM_<name>_Lens    thick glass in front, needs a see-through material
  SM_<name>_Flame   the small flame behind the lens
  SM_<name>_Handle  the folding strap on top
Units: metres, Z up, the lens looks along +X. Origin of all four = the middle of
the strap, where the hand holds it. The strap runs front to back, so in a
hanging hand the lens looks ahead.
"""
import math

import bmesh
from mathutils import Vector

from shapes.curves import smooth_path, steps
from shapes.mesh import finish, grid, new_bmesh
from shapes.solid import dent, lathe, recess, rod

# Heights are measured from the bottom of the lamp; finish() then moves
# everything down by GRIP_Z, so the strap's middle ends up at the origin.
GRIP_Z = 0.335                         # top of the strap: total height
BODY_R = 0.060
LENS_Z = 0.090                         # height of the lens's middle
LENS_X = 0.094                         # how far ahead the brass ring sits
TUBE_R = 0.047                         # short tube between body and lens
FLAME_Z = 0.076                        # bottom of the flame, top of the burner
FLAME_H = 0.030

# (radius, height) outlines, bottom centre -> outside -> top centre
BASE = [(0, 0.003), (0.068, 0.003), (0.071, 0.000), (0.074, 0.002), (0.074, 0.005), (0.070, 0.008),
        (0.065, 0.018), (0.063, 0.021), (0.063, 0.024), (BODY_R, 0.026)]
TOP = [(BODY_R, 0.154), (0.063, 0.155), (0.064, 0.157), (0.063, 0.159), (0.061, 0.160), (0.063, 0.161),
       (0.064, 0.163), (0.063, 0.165), (0.059, 0.167), (0.050, 0.183), (0.041, 0.199), (0.039, 0.201),
       (0.040, 0.203), (0.047, 0.217), (0.049, 0.218), (0.049, 0.221), (0.046, 0.222), (0.030, 0.220), (0, 0.220)]
COLLAR = 12                            # which band of TOP gets the air holes
CHIMNEY = [(0.041, 0.224, 0.0065), (0.037, 0.229, 0.0062), (0.027, 0.240, 0.0045), (0.016, 0.251, 0.0018),
           (0.013, 0.253, 0.0)]        # (radius, height, depth of the folds)
FOLDS = 9
FLAME = [(0, 0.00), (0.13, 0.05), (0.21, 0.18), (0.22, 0.32), (0.17, 0.52), (0.09, 0.75), (0.03, 0.92), (0, 1.00)]

# (radius, distance ahead) outlines around the lens's own axis
INSIDE = [(0.0470, 0.0925), (0.0445, 0.0920), (0.0445, 0.012), (0.042, -0.004), (0.035, -0.018), (0.024, -0.028), (0.012, -0.033),
          (0, -0.034)]                 # from the lens back to the bowl of the reflector
LENS = [(0.0465, 0.092), (0.042, 0.097), (0.034, 0.1015), (0.024, 0.105), (0.012, 0.107), (0, 0.1075)]

# Viewport colours only. Real materials live in Unreal (strict separation).
SLOTS = {
    "M_SignalLamp_Bronze": (0.070, 0.038, 0.018, 1.0),   # dark bronze
    "M_SignalLamp_Reflector": (0.55, 0.52, 0.45, 1.0),
    "M_SignalLamp_Lens": (0.75, 0.85, 0.78, 0.25),
    "M_SignalLamp_Brass": (0.300, 0.180, 0.070, 1.0),    # old and dark, unlike the hero's
    "M_Lantern_Flame": (1.00, 0.55, 0.12, 1.0),          # the same as in oil_lantern.py
}


def on_wall(angle, z, out=0.0):
    """A point on the round body. Angle 0 = under the lens."""
    return Vector(((BODY_R + out) * math.cos(angle), (BODY_R + out) * math.sin(angle), z))


def lathe_ahead(bm, profile, slot, segments=40):
    """lathe(), but around the lens's axis: (radius, distance ahead)."""
    old = set(bm.verts)
    lathe(bm, profile, slot, segments)
    for v in bm.verts:
        if v not in old:
            v.co = Vector((v.co.z, v.co.x, LENS_Z + v.co.y))


def wall(bm, slot):
    """The round body with a round hole in front, where the light comes out."""
    rows = [[on_wall(2 * math.pi * i / 64, z) for i in range(64)] for z in steps(0.026, 0.154, 29)]
    verts = [v for row in grid(bm, rows, slot, closed=True) for v in row]

    def off_axis(p):
        return math.hypot(p.y, p.z - LENS_Z)
    faces = {f for v in verts for f in v.link_faces}
    hole = [f for f in faces if f.calc_center_median().x > 0 and off_axis(f.calc_center_median()) < TUBE_R]
    bmesh.ops.delete(bm, geom=hole, context="FACES")
    for v in verts:
        if v.is_valid and v.co.x > 0 and any(e.is_boundary for e in v.link_edges) and 0.030 < v.co.z < 0.150:
            y, z = Vector((v.co.y, v.co.z - LENS_Z)).normalized() * (TUBE_R - 0.0005)
            v.co = Vector((math.sqrt(BODY_R ** 2 - y * y), y, LENS_Z + z))     # pull the edge onto the tube


def tube(bm, slot):
    """The short tube that carries the lens; its back end follows the round body."""
    ring = [(TUBE_R * math.cos(a), TUBE_R * math.sin(a)) for a in (2 * math.pi * i / 48 for i in range(48))]
    back = [(math.sqrt(BODY_R ** 2 - y * y) - 0.001, y, LENS_Z + z) for y, z in ring]
    front = [(LENS_X - 0.004, y, LENS_Z + z) for y, z in ring]
    grid(bm, [back, front], slot, closed=True)


def brass_ring(bm, slot):
    """The ring around the lens, with small notches along its edge."""
    count, edge = 96, [(0.0465, -0.005, 0), (0.0505, -0.004, 1), (0.0520, 0.000, 1), (0.0505, 0.004, 1),
                       (0.0455, 0.005, 0), (0.0465, -0.005, 0)]
    rows = []
    for radius, ahead, notched in edge:
        rows.append([(LENS_X + ahead, (radius - 0.0007 * notched * (i % 4 == 0)) * math.cos(2 * math.pi * i / count),
                      LENS_Z + (radius - 0.0007 * notched * (i % 4 == 0)) * math.sin(2 * math.pi * i / count))
                     for i in range(count)])
    grid(bm, rows, slot, closed=True)


def chimney(bm, slot):
    rows = [[((r + d * math.cos(FOLDS * a)) * math.cos(a), (r + d * math.cos(FOLDS * a)) * math.sin(a), z)
             for a in (2 * math.pi * i / (FOLDS * 8) for i in range(FOLDS * 8))] for r, z, d in CHIMNEY]
    count = len(rows[0])
    grid(bm, [[(0, 0, 0.227)] * count, *rows, [(0, 0, 0.2535)] * count], slot, closed=True)
    for a in (math.radians(d) for d in (45, 135, 225, 315)):                   # short feet: smoke gets out between them
        x, y = 0.028 * math.cos(a), 0.028 * math.sin(a)
        rod(bm, [(x, y, 0.217), (x, y, 0.232)], 0.0025, slot)


def strap(bm, path, width, thickness, slot):
    """A flat metal band along a path in the XZ plane."""
    rows = []
    for i, p in enumerate(path):
        along = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        up = Vector((-along.z, 0, along.x)) * thickness / 2
        side = Vector((0, width / 2, 0))
        rows.append([p + side + up, p - side + up, p - side - up, p + side - up])
    grid(bm, [[path[0]] * 4, *rows, [path[-1]] * 4], slot, closed=True)


def fittings(bm, metal):
    """Door frame around the lens, catch, wire loop, back handle, knob."""
    door = math.radians(62)
    corners = ((-door, 0.034), (door, 0.034), (door, 0.147), (-door, 0.147))
    path = []
    for (a, z), (b, y) in zip(corners, corners[1:] + corners[:1]):
        path += [on_wall(a + (b - a) * t, z + (y - z) * t, 0.0004) for t in steps(0, 1, 15)[:-1]]
    rod(bm, path, 0.0016, metal, closed=True)
    for z in (0.052, 0.126):                                                   # hinges
        rod(bm, [on_wall(door, z - 0.010, 0.002), on_wall(door, z + 0.010, 0.002)], 0.0032, metal)
    loop = [on_wall(-door - 0.10, 0.092 + 0.010 * math.sin(a), 0.0005 + 0.007 * (1 + math.cos(a)))
            for a in steps(0, 2 * math.pi, 17)[:-1]]
    rod(bm, loop, 0.0012, metal, closed=True)
    for a in (math.pi / 2, -math.pi / 2):                                      # catches between body and top
        rod(bm, [on_wall(a, 0.138, 0.001), on_wall(a, 0.150, 0.004), on_wall(a, 0.166, 0.004), on_wall(a, 0.172, -0.002)],
            0.0030, metal)
        rod(bm, [on_wall(a, 0.146, 0.004) - Vector((0.008, 0, 0)), on_wall(a, 0.146, 0.004) + Vector((0.008, 0, 0))],
            0.0018, metal)
    back = [(-0.058, 0, 0.138), (-0.092, 0, 0.138), (-0.101, 0, 0.134), (-0.104, 0, 0.126),
            (-0.104, 0, 0.054), (-0.101, 0, 0.046), (-0.092, 0, 0.042), (-0.058, 0, 0.042)]
    rod(bm, back, 0.0075, metal, sides=14)
    knob = [on_wall(math.radians(158), 0.090, out) for out in (-0.004, 0.009, 0.0091, 0.017)]
    rod(bm, knob, [0.0025, 0.0025, 0.0065, 0.0060], metal, sides=14)            # its axle starts inside the wall

def build_body(col, mats, name):
    metal, brass, tin = 0, 1, 2        # order of the slots passed to finish()
    bm = new_bmesh()
    lathe(bm, BASE, metal, segments=64)
    wall(bm, metal)
    bands = lathe(bm, TOP, metal, segments=64)
    recess(bands[COLLAR][::8], bm, 0.0012, 0.003)
    chimney(bm, metal)
    dent(bm, (-0.030, 0.055, 0.060), 0.030, 0.0030)    # years of work in the cave
    dent(bm, (-0.035, -0.045, 0.110), 0.024, 0.0025)
    dent(bm, (0.030, 0.045, 0.180), 0.020, 0.0020)
    fittings(bm, metal)
    tube(bm, metal)
    brass_ring(bm, brass)
    lathe_ahead(bm, INSIDE, tin)
    rod(bm, [(0, 0, 0.047), (0, 0, 0.066), (0, 0, 0.0661), (0, 0, 0.071), (0, 0, 0.0765)],
        [0.0060, 0.0060, 0.0110, 0.0110, 0.0040], brass, sides=16)              # burner
    for x in (-1, 1):                                                          # what the strap turns on
        rod(bm, [(x * 0.040, 0, 0.212), (x * 0.0545, 0, 0.212)], 0.0045, metal, sides=12)
    return finish(bm, f"SM_{name}_Body", col,
                  [mats[s] for s in ("M_SignalLamp_Bronze", "M_SignalLamp_Brass", "M_SignalLamp_Reflector")], lift=-GRIP_Z)


def build_lens(col, mats, name):
    bm = new_bmesh()
    lathe_ahead(bm, LENS, 0)                           # one thin layer, its edge hides in the brass ring
    return finish(bm, f"SM_{name}_Lens", col, [mats["M_SignalLamp_Lens"]], lift=-GRIP_Z, sharp_angle=80.0)


def build_flame(col, mats, name):
    bm = new_bmesh()
    lathe(bm, [(r * FLAME_H, FLAME_Z + h * FLAME_H) for r, h in FLAME], 0, segments=14)
    return finish(bm, f"SM_{name}_Flame", col, [mats["M_Lantern_Flame"]], lift=-GRIP_Z, sharp_angle=180.0)


def build_handle(col, mats, name):
    bm = new_bmesh()
    bow = smooth_path([(-0.053, 0, 0.206), (-0.054, 0, 0.250), (-0.053, 0, 0.292), (-0.042, 0, 0.322), (-0.022, 0, 0.333),
                       (0, 0, GRIP_Z), (0.022, 0, 0.333), (0.042, 0, 0.322), (0.053, 0, 0.292), (0.054, 0, 0.250),
                       (0.053, 0, 0.206)], 5)
    strap(bm, bow, 0.016, 0.0022, 0)
    grip = [p for p in bow if p.z > 0.326]
    rod(bm, grip, 0.0078, 0, sides=14)                 # rolled metal, so it doesn't cut into the hand
    return finish(bm, f"SM_{name}_Handle", col, [mats["M_SignalLamp_Bronze"]], lift=-GRIP_Z)


def build(col, mats, name):
    """All four meshes. mats comes from make_slots(SLOTS)."""
    return [part(col, mats, name) for part in (build_body, build_lens, build_flame, build_handle)]