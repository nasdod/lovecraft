"""The arena: the dark hall where the hero is lost and the creature falls.

Shape and mood from the Mammoth Cave references: a wide, low vault with long
curved ledges, layered grey walls hollowed at the foot, broken slabs on gravel.
A massive central wall is joined to the ceiling at its south end; its north end
has collapsed into a slope of slabs.

The main action is in the north-east (HERO, CREATURE). The creature comes out
of the low mouth in the north wall. The guide comes from the real passage, in
the west: his light shows around and over the broken wall before he does.

Same origin as patch_blockout.py. South is -Y, east is +X.
"""
import math
import random

import blockout_parts as parts
import passage
import rock_shapes as shapes
from rock_shapes import curve, interpolate, nearest, smoothstep, wobble

X_MIN, EXIT_Y, FLOOR = passage.EXIT      # west wall, passage exit and floor height come from the passage
X_MAX, Y_MIN, Y_MAX = X_MIN + 30.0, -30.0, -5.0
WALL = 1.0                               # rock behind every surface
BOTTOM, TOP = FLOOR - 1.5, FLOOR + 11.0  # walls end hidden under the floor and above the ceiling

# The action
HERO = (40.8, -11.8)                     # rock at his back, stones at his feet
CREATURE = (38.2, -9.6)                  # where it falls
CLEAR = 3.4                              # metres kept free of slabs and heaps around them
ROUTE = ((14.0, -13.0), (20.0, -11.5), (27.0, -8.9), (33.0, -8.3), (38.5, -10.5))  # the guide's way
ROUTE_HALF = 1.5                         # half the width kept clear along it

# Ceiling: a vault that rises in curved steps from the walls to the middle.
CEILING_EDGE = 6.0                       # height at the walls
CEILING_STEP = 0.62                      # height of one ledge
CEILING_STEP_WIDTH = 2.6                 # metres from one ledge to the next
CEILING_BUMPS = 0.28
CEILING_GRID = 0.75                      # larger = more low poly

# Walls: how far they stick out into the room
WAVES, LEDGE, BLOCKS = 0.7, 0.3, 0.18    # slow bulges, one layer over the next, broken blocks
CORNER, CORNER_REACH = 2.6, 6.0          # corners are filled this much, so the plan isn't a box

# Floor
ROUGHNESS = 0.13
MOUND, MOUND_REACH = 0.9, 4.0            # gravel banked against the walls
HEAPS = ((35.2, -14.6, 3.9, 1.5), (34.5, -26.0, 4.5, 1.2), (18.0, -25.5, 4.0, 1.0))   # x, y, radius, height
FLOOR_STEP = 0.5
FLOOR_DEPTH = 0.6

# Central wall: Ars's sketch (turned towards the north, clear of the action).
PILLAR = (29.6, -17.4)                   # centre
PILLAR_LENGTH, PILLAR_THICKNESS = 13.0, 4.2
PILLAR_ANGLE = 63.0                      # degrees from east, counter-clockwise
# Where it broke: height left standing, by distance from its centre towards the north end.
BREAK = ((-1.3, 11.0), (-1.0, 7.0), (0.9, 6.1), (1.5, 4.3), (3.3, 3.5), (4.0, 1.9), (6.5, 1.2))
BREAK_STEP = 0.8                         # it broke along the layers, in steps this high

# Openings: line of floor points from inside the room outwards, then
# (metres along it, width, height, lean of the top), then the shape's seed.
OPENINGS = {
    "Exit": (((18.5, EXIT_Y), (14.5, EXIT_Y), (12.4, EXIT_Y)),
             ((0.0, 3.3, 3.3, 0.3), (3.0, 2.5, 2.7, 0.2), (5.0, 2.1, 2.5, 0.0)), 81.0),
    "North": (((38.0, -9.5), (38.0, -4.8), (38.8, -1.8), (41.0, 0.8)),              # low and wide: the creature's
              ((0.0, 4.4, 2.6, 0.0), (3.0, 3.7, 2.1, 0.1), (5.0, 3.2, 1.9, 0.2), (12.0, 1.8, 1.5, 0.0)), 95.0),
    "South": (((23.5, -25.5), (23.5, -30.3), (22.6, -33.2), (20.4, -35.8)),         # tall leaning crack
              ((0.0, 2.2, 4.2, 0.4), (3.5, 1.6, 3.7, 0.7), (5.0, 1.3, 3.5, 0.8), (12.0, 0.9, 2.6, 0.5)), 113.0),
    "East": (((39.5, -23.5), (44.3, -23.5), (47.3, -22.6), (49.8, -20.4)),          # rounded, leaning
             ((0.0, 3.1, 3.1, -0.3), (3.5, 2.5, 2.7, -0.5), (5.0, 2.2, 2.5, -0.4), (12.0, 1.4, 1.8, 0.0)), 127.0),
}
DEAD_ENDS = {"North": (34.5, 44.5, -4.0, 3.5), "South": (17.0, 27.0, -38.5, -31.0),   # rock around them: x0, x1, y0, y1
             "East": (45.0, 52.5, -27.0, -17.5)}

EYE = FLOOR + 1.7
CAMERAS = {
    "CAM_01_ArenaWide": ((X_MIN + 2.5, EXIT_Y, EYE), (88.0, 0.0, -95.0)),        # scene 1: coming in, the broken wall ahead
    "CAM_07_HeroSpot": ((*HERO, EYE), (78.0, 0.0, 38.0)),                        # scene 7: the hero faces the north mouth
    "CAM_13b_Exit": ((*HERO, EYE), (88.0, 0.0, 92.0)),                           # scene 13b: where the guide's light appears
    "CAM_20_ArenaWide": ((X_MAX - 4.0, Y_MIN + 5.0, FLOOR + 3.6), (82.0, 0.0, 42.0)),
}

LINES = {name: [(x, y, FLOOR) for x, y in line] for name, (line, _, _) in OPENINGS.items()}
WAYS = {name: curve(line, 0.25) for name, line in LINES.items()}
WALK = curve([(x, y, FLOOR) for x, y in ROUTE], 0.25)


def span(a, b, step):
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def to_wall(x, y):
    """Distance to the nearest wall, with rounded corners."""
    dx, dy = min(x - X_MIN, X_MAX - x), min(y - Y_MIN, Y_MAX - y)
    r = CORNER_REACH
    if dx < r and dy < r:
        return max(0.0, r - math.hypot(r - dx, r - dy))
    return max(0.0, min(dx, dy))


def ceiling_height(x, y):
    wave = to_wall(x, y) / CEILING_STEP_WIDTH + 0.55 * wobble(x, y, 7.0, 300.0) + 0.2 * wobble(x, y, 2.6, 301.0) + 5.0
    steps = int(wave) + smoothstep(0.6, 1.0, wave % 1.0) - 5.0
    bumps = CEILING_BUMPS * (wobble(x, y, 4.0, 302.0) + 0.5 * wobble(x, y, 1.8, 303.0))
    return FLOOR + CEILING_EDGE + CEILING_STEP * steps + bumps


def clear_space(x, y):
    """0 where people walk, act or go through an opening, 1 where rock may pile up."""
    action = min(math.dist((x, y), HERO), math.dist((x, y), CREATURE))
    walk = nearest(WALK, x, y)[0]
    door = min(nearest(way, x, y)[0] for way in WAYS.values())
    return min(smoothstep(CLEAR * 0.7, CLEAR * 1.3, action), smoothstep(ROUTE_HALF, ROUTE_HALF * 2.0, walk),
               smoothstep(1.3, 3.0, door))


def floor_height(x, y):
    bumps = ROUGHNESS * (wobble(x, y, 3.2, 310.0) + 0.5 * wobble(x, y, 1.3, 311.0))
    mound = MOUND * (0.7 + 0.6 * wobble(x, y, 5.0, 312.0)) * (1.0 - smoothstep(0.0, MOUND_REACH, to_wall(x, y)))
    heaps = sum(h * (1.0 - smoothstep(0.0, 1.0, math.dist((x, y), (hx, hy)) / r)) for hx, hy, r, h in HEAPS)
    level = smoothstep(X_MIN - WALL, X_MIN + 1.5, x)            # meets the passage floor without a step
    return FLOOR + (bumps + (mound + heaps) * clear_space(x, y)) * level


def on_floor(x, y):
    in_room = X_MIN - WALL < x < X_MAX + 0.5 and Y_MIN - 0.5 < y < Y_MAX + 0.5
    return in_room or min(nearest(WAYS[name], x, y)[0] for name in DEAD_ENDS) < 2.4


def wall_bulge(name, length):
    """How a wall sticks out: slow waves, a ledge per layer, broken blocks, hollow at the
    foot, leaning in under the ceiling and filling the corners. Never below 5 cm."""
    rng = random.Random(name)
    steps = [rng.uniform(-LEDGE, LEDGE) for _ in range(60)]
    seed = rng.uniform(0.0, 100.0)
    s0, s1 = length

    def bulge(s, z, layer):
        up = (z - FLOOR) / CEILING_EDGE
        waves = 0.8 + WAVES * (1.2 * wobble(s, 0.0, 8.0, seed) + 0.4 * wobble(s, z, 3.0, seed + 7.0))
        block = random.Random(f"{name} {layer} {round(s, 2)}").uniform(-BLOCKS, BLOCKS)
        foot = -0.5 * (1.0 - smoothstep(0.2, 1.3, z - FLOOR))
        corner = CORNER * (1.0 - smoothstep(0.0, CORNER_REACH, min(s - s0, s1 - s))) ** 2
        return max(0.05, waves + steps[layer] + block + foot + 1.2 * smoothstep(0.55, 1.1, up) + corner)
    return bulge


def opening_rings(name):
    line, sizes, seed = LINES[name], OPENINGS[name][1], OPENINGS[name][2]
    return shapes.tunnel_rings(seed, curve(line, 0.7), sizes, base=-0.5, rough=0.13)


def build_walls(col, rock):
    walls = (("North", "x", Y_MAX, -1, X_MIN, X_MAX), ("South", "x", Y_MIN, 1, X_MIN, X_MAX),
             ("West", "y", X_MIN, 1, Y_MIN, Y_MAX), ("East", "y", X_MAX, -1, Y_MIN, Y_MAX))
    for side, axis, face, into, s0, s1 in walls:
        name = f"SM_BO_Arena_Wall{side}"
        wall = shapes.strata_wall(name, col, rock, axis, span(s0 - WALL, s1 + WALL, 1.1), lambda s, f=face: f, into,
                                  lambda s, f=face, i=into: f - i * WALL,
                                  shapes.layer_heights(name, BOTTOM, TOP, 0.3, 0.95), wall_bulge(name, (s0, s1)),
                                  lambda s, z: 0.35 * wobble(s, 0.0, 9.0, 320.0) * smoothstep(3.0, 5.0, z - FLOOR))
        shapes.carve(wall, opening_rings("Exit" if side == "West" else side))
    for side, (x0, x1, y0, y1) in DEAD_ENDS.items():
        block = parts.box(f"SM_BO_Arena_DeadEnd{side}", col, rock, x0, x1, y0, y1, BOTTOM, FLOOR + 5.0)
        shapes.carve(block, opening_rings(side))


def build_ceiling(col, rock):
    ys = span(Y_MIN - WALL, Y_MAX + WALL, CEILING_GRID)
    shapes.uneven_slab("SM_BO_Arena_Ceiling", col, rock, span(X_MIN - WALL, X_MAX + WALL, CEILING_GRID),
                       lambda x: ys, ceiling_height, TOP, smooth=False)


def build_floor(col, gravel):
    shapes.ground_patch("SM_BO_Arena_Floor", col, gravel, X_MIN - WALL, 53.0, -39.0, 4.0, FLOOR_STEP,
                        on_floor, floor_height, FLOOR_DEPTH)


def along_pillar(x, y):
    """Position measured from the pillar's centre: (towards its north end, across it)."""
    a = math.radians(PILLAR_ANGLE)
    dx, dy = x - PILLAR[0], y - PILLAR[1]
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


def break_height(x, y):
    """The broken top of the central wall: steps along the layers, with a ragged slope."""
    t, side = along_pillar(x, y)
    h = interpolate(BREAK, t + 0.4 * side + 1.6 * wobble(x, y, 1.7, 330.0))
    step = h / BREAK_STEP
    return FLOOR + BREAK_STEP * (int(step) + smoothstep(0.75, 1.0, step % 1.0)) + 0.15 * wobble(x, y, 0.9, 331.0)


def build_central_wall(col, rock):
    name = "SM_BO_Arena_CentralWall"
    a = math.radians(PILLAR_ANGLE)
    outline = []
    for i in range(34):                      # a rounded rectangle, seen from above
        t = math.tau * i / 34
        u = math.copysign(abs(math.cos(t)) ** 0.6, math.cos(t)) * PILLAR_LENGTH / 2
        v = math.copysign(abs(math.sin(t)) ** 0.6, math.sin(t)) * PILLAR_THICKNESS / 2
        nu, nv = math.cos(t) / PILLAR_LENGTH, math.sin(t) / PILLAR_THICKNESS
        n = math.hypot(nu, nv)
        nu, nv = nu / n, nv / n
        outline.append((PILLAR[0] + u * math.cos(a) - v * math.sin(a), PILLAR[1] + u * math.sin(a) + v * math.cos(a),
                        nu * math.cos(a) - nv * math.sin(a), nu * math.sin(a) + nv * math.cos(a)))
    rng = random.Random(name)
    steps = [rng.uniform(-0.28, 0.28) for _ in range(60)]

    def bulge(i, z, layer):
        x, y = outline[i][:2]
        block = random.Random(f"{name} {layer} {i}").uniform(-0.13, 0.13)
        foot = -0.45 * (1.0 - smoothstep(0.2, 1.4, z - FLOOR))
        return (0.45 * wobble(x + z * 0.3, y, 3.5, 340.0) + steps[layer] + block + foot
                + 1.1 * smoothstep(4.0, 8.0, z - FLOOR) - 0.35)

    wall = shapes.strata_pillar(name, col, rock, outline, shapes.layer_heights(name, BOTTOM, TOP, 0.3, 0.9), bulge)
    x, y = PILLAR
    ys = span(y - 10.0, y + 10.0, 0.45)
    broken = shapes.uneven_slab("pillar_break", col, rock, span(x - 9.0, x + 9.0, 0.45), lambda _: ys,
                                break_height, TOP + 2.0, smooth=False)
    shapes.cut(wall, broken)


def build_stones(col, rock):
    rng = random.Random("arena stones")
    slabs, rubble = [], []
    for hx, hy, r, _ in HEAPS:                       # flat slabs, broken from the wall and the ceiling
        for _ in range(26 if (hx, hy, r, _) == HEAPS[0] else 13):
            angle, off = rng.uniform(0.0, math.tau), r * 0.95 * math.sqrt(rng.random())
            x, y = hx + off * math.cos(angle), hy + off * math.sin(angle)
            size = rng.uniform(0.7, 2.1) * (1.0 - 0.4 * off / r)
            if clear_space(x, y) > 0.5 and to_wall(x, y) > 1.5:
                slabs.append((x, y, floor_height(x, y), size))
    while len(rubble) < 260:
        x, y = rng.uniform(X_MIN + 1.0, X_MAX - 1.0), rng.uniform(Y_MIN + 1.0, Y_MAX - 1.0)
        near = max([1.0 - to_wall(x, y) / 5.0] + [1.2 - math.dist((x, y), h[:2]) / h[2] for h in HEAPS])
        if rng.random() < max(0.05, near) and clear_space(x, y) > 0.3:
            rubble.append((x, y, floor_height(x, y), rng.uniform(0.1, 0.42)))
    by_hero = []                                     # the fragments he gathers and throws
    for _ in range(16):
        angle, off = rng.uniform(0.0, math.tau), rng.uniform(0.6, 1.7)
        x, y = HERO[0] + off * math.cos(angle), HERO[1] + off * math.sin(angle)
        by_hero.append((x, y, floor_height(x, y), rng.uniform(0.1, 0.24)))
    shapes.stones("SM_BO_Arena_Slabs", col, rock, slabs, chips=3, flatness=0.24, wear=0.05, tilt=28.0)
    shapes.stones("SM_BO_Arena_Rubble", col, rock, rubble, chips=2, tilt=20.0)
    shapes.stones("SM_BO_Arena_HeroStones", col, rock, by_hero, chips=5)


def build(col, mats):
    """The whole arena."""
    rock = mats["M_Blockout_RockArena"]
    build_floor(col, mats["M_Blockout_Floor"])
    build_walls(col, rock)
    build_ceiling(col, rock)
    build_central_wall(col, rock)
    build_stones(col, rock)