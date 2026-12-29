"""An oil hand lantern of the railway type, about 1900. Shared by all stories.

A story makes its own small file that calls build() and saves the result.
Four meshes, because each one behaves differently in Unreal:
  SM_<name>_Body    metal: oil tank, burner, wire guard, vented top
  SM_<name>_Globe   glass, needs a see-through material
  SM_<name>_Flame   glows, and shrinks and flickers when the light dies
  SM_<name>_Handle  wire bail with a wooden grip
Units: metres, Z up. Origin of all four = the middle of the grip, where the
hand holds it, so the lantern swings from the hand.
"""
import math

from shapes.mesh import finish, new_bmesh
from shapes.solid import dent, lathe, recess, ring, rod

# Heights are measured from the bottom of the lantern; finish() then moves
# everything down by GRIP_Z, so the grip ends up at the origin.
GRIP_Z = 0.330                         # top of the handle: total height
EAR_Z = 0.176                          # where the handle hooks on
EAR_X = 0.060
FLAME_Z = 0.083                        # bottom of the flame, top of the wick
FLAME_H = 0.032
GUARD_R = 0.058                        # wire cage, just outside the glass
GUARD_WIRES = 4
WIRE = 0.0017                          # wire thickness (radius)

# (radius, height) outlines, bottom centre -> outside -> top centre
TANK = [(0, 0.004), (0.054, 0.004), (0.056, 0.000), (0.063, 0.000), (0.065, 0.003), (0.063, 0.007),
        (0.060, 0.010), (0.060, 0.022), (0.060, 0.034), (0.063, 0.037), (0.063, 0.041), (0.059, 0.044),
        (0.050, 0.050), (0.046, 0.053), (0.046, 0.063), (0.042, 0.065), (0.040, 0.060), (0, 0.060)]
BURNER = [(0.022, 0.059), (0.022, 0.066), (0.025, 0.068), (0.025, 0.071), (0.018, 0.075), (0.009, 0.080), (0, 0.080)]
GLOBE = [(0.040, 0.061), (0.044, 0.068), (0.050, 0.082), (0.053, 0.098), (0.053, 0.112),
         (0.050, 0.128), (0.044, 0.142), (0.040, 0.150)]
TOP = [(0, 0.150), (0.038, 0.150), (0.044, 0.146), (0.047, 0.148), (0.047, 0.156), (0.060, 0.160), (0.062, 0.163),
       (0.060, 0.166), (0.048, 0.174), (0.038, 0.186), (0.034, 0.190), (0.032, 0.193), (0.032, 0.207),
       (0.035, 0.209), (0.035, 0.212), (0.030, 0.215), (0.033, 0.224), (0.044, 0.232), (0.045, 0.235),
       (0.042, 0.237), (0.024, 0.243), (0.008, 0.246), (0, 0.246)]
VENT_BAND = 11                         # which band of TOP holds the air slots
FLAME = [(0, 0.00), (0.13, 0.05), (0.21, 0.18), (0.22, 0.32), (0.17, 0.52), (0.09, 0.75), (0.03, 0.92), (0, 1.00)]

# Viewport colours only. Real materials live in Unreal (strict separation).
SLOTS = {
    "M_Lantern_Metal": (0.045, 0.045, 0.050, 1.0),  # black lacquered tin
    "M_Lantern_Brass": (0.45, 0.30, 0.10, 1.0),
    "M_Lantern_Wood": (0.20, 0.10, 0.045, 1.0),
    "M_Lantern_Glass": (0.85, 0.90, 0.85, 0.20),
    "M_Lantern_Flame": (1.00, 0.55, 0.12, 1.0),
}


def around(radius, angle, z):
    return (radius * math.cos(angle), radius * math.sin(angle), z)


def build_body(col, mats, name):
    metal, brass = 0, 1                # order of the slots passed to finish()
    bm = new_bmesh()
    lathe(bm, TANK, metal, segments=40)
    dent(bm, (0.045, -0.045, 0.024), 0.030, 0.0035)   # it has been dropped before
    dent(bm, (-0.058, -0.020, 0.030), 0.018, 0.0020)
    bands = lathe(bm, TOP, metal, segments=40)
    recess(bands[VENT_BAND][::4], bm, 0.0008, 0.004)

    lathe(bm, BURNER, brass, segments=20)
    rod(bm, [(0, -0.004, 0.081), (0, 0.004, 0.081)], 0.0022, brass, sides=10)          # wick end
    # Wick wheel: an axle out through the collar, a small wheel at its end.
    rod(bm, [(0, -0.020, 0.057), (0, -0.063, 0.057), (0, -0.0631, 0.057), (0, -0.067, 0.057)],
        [0.0014, 0.0014, 0.0075, 0.0075], brass, sides=14)
    # Oil filler cap on the tank's shoulder.
    rod(bm, [(0, 0.051, 0.044), (0, 0.056, 0.055)], 0.0065, brass, sides=14)

    for i in range(GUARD_WIRES):
        a = math.pi / 4 + 2 * math.pi * i / GUARD_WIRES
        rod(bm, [around(0.058, a, 0.040), around(GUARD_R + 0.001, a, 0.060), around(GUARD_R + 0.003, a, 0.085),
                 around(GUARD_R + 0.004, a, 0.105), around(GUARD_R + 0.003, a, 0.130),
                 around(GUARD_R, a, 0.150), around(0.055, a, 0.164)], WIRE, metal, sides=10)
    ring(bm, GUARD_R + 0.0055, 0.090, WIRE, metal, segments=40)
    ring(bm, GUARD_R + 0.0055, 0.122, WIRE, metal, segments=40)

    for side in (-1, 1):                              # ears that hold the handle
        rod(bm, [(side * 0.042, 0, EAR_Z), (side * (EAR_X + 0.001), 0, EAR_Z)], 0.0045, metal, sides=10)
    return finish(bm, f"SM_{name}_Body", col, [mats["M_Lantern_Metal"], mats["M_Lantern_Brass"]], lift=-GRIP_Z)


def build_globe(col, mats, name):
    bm = new_bmesh()
    lathe(bm, GLOBE, 0, segments=40)                  # one thin layer; its ends hide in the metal
    return finish(bm, f"SM_{name}_Globe", col, [mats["M_Lantern_Glass"]], lift=-GRIP_Z, sharp_angle=80.0)


def build_flame(col, mats, name):
    bm = new_bmesh()
    lathe(bm, [(r * FLAME_H, FLAME_Z + h * FLAME_H) for r, h in FLAME], 0, segments=14)
    return finish(bm, f"SM_{name}_Flame", col, [mats["M_Lantern_Flame"]], lift=-GRIP_Z, sharp_angle=180.0)


def build_handle(col, mats, name):
    wire, wood = 0, 1
    bm = new_bmesh()
    rise = GRIP_Z - EAR_Z
    half = [(EAR_X - 0.006, 0, EAR_Z), (EAR_X + 0.003, 0, EAR_Z), (EAR_X + 0.007, 0, EAR_Z + 0.006)]
    half += [((EAR_X + 0.008) * math.cos(a) ** 0.6, 0, EAR_Z + 0.045 + (rise - 0.045) * math.sin(a))
             for a in (math.radians(d) for d in range(0, 85, 7))]
    path = half + [(0, 0, GRIP_Z)] + [(-x, y, z) for x, y, z in reversed(half)]
    rod(bm, path, 0.0021, wire, sides=10)
    grip = [(-0.043, 0.0050), (-0.041, 0.0075), (-0.030, 0.0088), (0.0, 0.0098), (0.030, 0.0088),
            (0.041, 0.0075), (0.043, 0.0050)]
    rod(bm, [(x, 0, GRIP_Z) for x, _ in grip], [r for _, r in grip], wood, sides=14)
    return finish(bm, f"SM_{name}_Handle", col, [mats["M_Lantern_Metal"], mats["M_Lantern_Wood"]], lift=-GRIP_Z)


def build(col, mats, name):
    """All four meshes. mats comes from make_slots(SLOTS)."""
    return [part(col, mats, name) for part in (build_body, build_globe, build_flame, build_handle)]