"""The path hall: the big tourist avenue of scene 2, with its sizes and layout.

Shape and mood from the Mammoth Cave (Kentucky) references: a wide hall under
a low, bumpy, flowing ceiling, layered walls, sandy earth rising against the south wall,
and a worn trail between two loose lines of stones. North of the trail the
floor breaks off into still water that runs on into the dark.

Same origin as patch_blockout.py: the passage mouth, at the south wall (y = 0).
"""
import random

import blockout_parts as parts
import rock_shapes as shapes
from rock_shapes import interpolate, smoothstep, wobble

X_MIN, X_MAX = -70.0, 30.0              # 100 m long
WALL = 1.0                              # rock thickness behind every surface
WALL_TOP = 17.0                         # walls end hidden above the ceiling

# Ceiling height along the hall: low over the passage mouth, high in the west.
CEILING = ((-70.0, 14.0), (-45.0, 12.5), (-20.0, 9.5), (0.0, 8.0), (12.0, 8.3), (30.0, 10.0))
CEILING_FAR = 0.6                       # over the far water it sinks to this share of the height
CEILING_ARCH = 1.3                      # it curves down this much towards the south and end walls
CEILING_BUMPS = 0.6                     # broad, soft bumps, metres up and down
CEILING_LEDGE = 0.45                    # height of the few soft steps between rock layers
CEILING_GRID = 1.3                      # metres between points: larger = more low poly

# Trail centre line (x, y) and its shape.
TRAIL = ((-71.0, 10.5), (-48.0, 13.0), (-26.0, 11.0), (-8.0, 12.0), (8.0, 11.5), (31.0, 10.0))
TRAIL_HALF = 1.25                       # half its width
TRAIL_DEPTH = 0.10                      # worn this deep into the earth
TRAIL_BANK = 0.07                       # earth pushed up along both sides
STONE_LINE = 1.75                       # stones lie this far from the centre line

# Floor
MOUND = 1.6                             # highest earth mound against the south wall
MOUND_REACH = 6.0                       # and how far it reaches into the hall
ROUGHNESS = 0.16                        # gentle bumps everywhere
HEAPS = ((-9.0, 6.5, 3.2, 1.1), (-27.0, 6.0, 3.8, 1.3), (-47.0, 7.0, 4.0, 1.4),  # single heaps of earth:
         (16.0, 5.5, 3.5, 1.2), (-55.0, 19.0, 4.2, 1.2), (-29.0, 17.0, 3.0, 0.9))  # x, y, radius, height

# Water: the floor breaks off along EDGE; beyond it the water runs to FAR_Y,
# much farther than any lantern reaches, so its end is never seen.
EDGE = ((-71.0, 27.0), (-34.0, 23.0), (-12.0, 18.0), (-5.0, 15.5), (3.0, 16.5), (31.0, 16.0))
FAR_Y = 60.0
WATER_BOTTOM = -5.0
WATER_LEVEL = -2.5

EDGE_RAGGED = 0.7                       # the edge is broken in and out by up to this much

# Walls: how far they stick out into the hall
WAVES = 1.3                             # big slow bulges, like buttresses
LEDGE = 0.45                            # one layer sticking out over the next
BLOCKS = 0.22                           # broken blocks within a layer

# Openings in the south wall. The first is the real passage: it must stay within
# 2 x 2.2 m where it meets the tunnel behind. The rest are dead ends.
# x, width, height, lean of the top, how far the tunnel turns aside, seed
MOUTHS = ((0.0, 2.3, 2.7, 0.15, 0.0, 3.0),       # rounded, a little skewed
          (-38.0, 3.3, 2.0, -0.2, 2.0, 11.0),    # low and wide, stoop to enter
          (-16.0, 1.5, 3.6, 0.7, -1.6, 24.0),    # tall leaning crack
          (8.0, 2.5, 2.4, -0.45, 1.4, 38.0))     # almost round, leaning west
PASSAGE_FIT = (1.75, 2.1)                         # width, height of the real one at the tunnel
DEAD_END = 7.0                                    # how deep the dead ends go
MOUTH_X = tuple(m[0] for m in MOUTHS)

# Fallen blocks (x, y, size). Kept clear of the trail and every opening.
BOULDERS = ((-5.5, 3.0, 1.5), (-9.0, 2.4, 1.0), (-23.5, 3.4, 2.4), (-27.0, 2.6, 1.4), (-31.0, 4.6, 1.0),
            (-46.0, 3.6, 2.3), (-50.0, 5.6, 1.4), (-58.0, 4.2, 2.8), (-63.0, 6.5, 1.6),
            (14.5, 3.0, 1.8), (19.5, 4.4, 2.5), (24.5, 6.0, 1.4), (-37.0, 19.5, 1.8), (-58.0, 21.0, 2.2))


def span(a, b, step):
    """Evenly spaced positions from a to b, about `step` apart."""
    n = max(1, round((b - a) / step))
    return [a + (b - a) * i / n for i in range(n + 1)]


def ceiling_height(x, y):
    """The big shape: low over the passage, high in the west, sinking over the water."""
    return interpolate(CEILING, x) * (1.0 - (1.0 - CEILING_FAR) * smoothstep(20.0, FAR_Y, y))


def ceiling_surface(x, y):
    """The big shape plus arch, soft bumps and a few long ledges."""
    to_wall = min(y, x - X_MIN, X_MAX - x)
    arch = CEILING_ARCH * (1.0 - smoothstep(0.0, 7.0, to_wall)) ** 2
    bumps = CEILING_BUMPS * (1.2 * wobble(x, y * 1.4, 7.0, 100.0) + 0.7 * wobble(x, y, 3.3, 101.0)
                             + 0.35 * wobble(x, y, 1.7, 104.0))
    # Rock layers: where this slow wave crosses a whole number, the ceiling steps.
    wave = 2.2 * wobble(x, y * 1.8, 17.0, 102.0) + 0.25 * wobble(x, y, 4.0, 103.0) + 10.0
    ledge = CEILING_LEDGE * (int(wave) + smoothstep(0.75, 1.0, wave % 1.0) - 10.0)
    return ceiling_height(x, y) - arch + bumps + ledge


def edge_y(x):
    """Where the floor breaks off at x: the smooth EDGE line, broken up."""
    return interpolate(EDGE, x) + EDGE_RAGGED * (0.7 * wobble(x, 0.0, 3.5, 80.0) + 0.6 * wobble(x, 0.0, 1.3, 81.0))


def floor_height(x, y):
    """Ground height: bumps, mounds and heaps, the trail worn in, level at every opening."""
    bumps = ROUGHNESS * (wobble(x, y, 5.0) + 0.35 * wobble(x, y, 1.7, 9.0))
    lumps = 0.65 + 0.35 * wobble(x, y, 4.0, 20.0) + 0.3 * wobble(x, 0.0, 9.0, 30.0)
    mound = MOUND * max(0.0, lumps) * (1.0 - smoothstep(0.0, MOUND_REACH, y))
    door = min(abs(x - m) for m in MOUTH_X)
    away_from_door = max(smoothstep(1.3, 4.0, door), smoothstep(2.0, 6.0, y))
    heaps = sum(h * (1.0 - smoothstep(0.0, 1.0, ((x - hx) ** 2 + (y - hy) ** 2) ** 0.5 / r)) for hx, hy, r, h in HEAPS)
    z = (bumps + mound + heaps * lumps) * away_from_door
    off = abs(y - interpolate(TRAIL, x))
    on_trail = 1.0 - smoothstep(TRAIL_HALF * 0.7, TRAIL_HALF * 1.5, off)
    bank = max(0.0, 1.0 - abs(off - STONE_LINE) / 0.6)
    z = z * (1.0 - 0.8 * on_trail) - TRAIL_DEPTH * on_trail + TRAIL_BANK * bank
    to_edge = edge_y(x) - y
    return z * smoothstep(0.0, 2.0, to_edge)


def floor_rows(x):
    """Rows of ground points across the hall: close together at the trail, wider elsewhere."""
    trail, edge = interpolate(TRAIL, x), edge_y(x)
    near, far = trail - 2.25, trail + 2.25
    return span(0.0, near, near / 9)[:-1] + span(near, far, 4.5 / 10) + span(far, edge, (edge - far) / 8)[1:]


def wall_bulge(name, height_at):
    """How a hall wall sticks out: slow waves, a ledge per layer, broken blocks,
    hollow at the foot and leaning inwards near the ceiling. Never below 5 cm."""
    rng = random.Random(name)
    steps = [rng.uniform(-LEDGE, LEDGE) for _ in range(60)]
    seed = rng.uniform(0.0, 100.0)

    def bulge(s, z, layer):
        up = z / height_at(s)
        waves = 1.3 + WAVES * (1.3 * wobble(s, 0.0, 13.0, seed) + 0.4 * wobble(s, z, 4.0, seed + 7.0))
        block = random.Random(f"{name} {layer} {round(s, 2)}").uniform(-BLOCKS, BLOCKS)
        foot = -0.6 * (1.0 - smoothstep(0.3, 1.6, z))
        lean = 1.8 * smoothstep(0.55, 1.0, up)
        return max(0.05, waves + steps[layer] + block + foot + lean)
    return bulge


def layer_rise(s, z):
    """Layers of the south wall rise and dip along it, above the openings."""
    return 0.6 * wobble(s, 0.0, 11.0, 40.0) * smoothstep(3.0, 5.0, z)


def mouth_rings(mouth, ys):
    """Cross-sections of one opening at the given y: flaring out into the hall,
    narrowing and turning aside behind the wall."""
    x, width, height, lean, turn, seed = mouth
    rings = []
    for y in ys:
        w, h, inside = width, height, smoothstep(0.0, DEAD_END, -y)
        if mouth is MOUTHS[0]:                 # shrink to fit the passage behind the wall
            fit = 1.0 - smoothstep(0.0, 1.5, y)
            w, h = w + (PASSAGE_FIT[0] - w) * fit, h + (PASSAGE_FIT[1] - h) * fit
        flare = 1.0 + 0.10 * max(0.0, y) - 0.3 * inside
        rings.append(shapes.cave_ring(seed, x + turn * inside, y, w * flare, h * flare,
                                      lean * (1.0 - inside), -0.4))
    return rings


def build_ceiling(col, rock):
    ys = span(-WALL, FAR_Y + WALL, CEILING_GRID)
    shapes.uneven_slab("SM_BO_Path_Ceiling", col, rock, span(X_MIN - WALL, X_MAX + WALL, CEILING_GRID),
                       lambda x: ys, ceiling_surface, WALL_TOP, smooth=False)


def build_walls(col, rock):
    name = "SM_BO_Path_WallSouth"
    wall = shapes.strata_wall(name, col, rock, "x", span(X_MIN - WALL, X_MAX + WALL, 1.5), lambda s: 0.0, 1,
                              lambda s: -WALL, shapes.layer_heights(name, -WALL, WALL_TOP, 0.35, 1.2),
                              wall_bulge(name, lambda s: ceiling_height(s, 0.0)), layer_rise)
    for mouth in MOUTHS:
        shapes.carve(wall, mouth_rings(mouth, (6.0, 4.0, 3.0, 2.25, 1.5, 0.75, 0.0, -WALL, -WALL - 0.5)))
    # End walls run on over the water, down to its bottom.
    for side, x, into in (("West", X_MIN, 1), ("East", X_MAX, -1)):
        name = f"SM_BO_Path_Wall{side}"
        shapes.strata_wall(name, col, rock, "y", span(0.0, FAR_Y, 2.0), lambda s, x=x: x, into,
                           lambda s, x=x, into=into: x - into * WALL,
                           shapes.layer_heights(name, WATER_BOTTOM, WALL_TOP, 0.35, 1.2),
                           wall_bulge(name, lambda s, x=x: ceiling_height(x, s)))


def build_floor(col, earth):
    shapes.uneven_slab("SM_BO_Path_Floor", col, earth, span(X_MIN - WALL, X_MAX + WALL, 1.0), floor_rows,
                  floor_height, -WALL)


def build_water(col, rock, water):
    """The rock cliff under the floor's edge, and still water running into the dark."""
    x0, x1 = X_MIN - WALL, X_MAX + WALL
    name = "SM_BO_Path_ChasmCliff"
    rng = random.Random(name)
    steps = [rng.uniform(0.0, 0.5) for _ in range(20)]
    shapes.strata_wall(name, col, rock, "x", span(x0, x1, 1.0), edge_y, 1, lambda s: edge_y(s) - WALL,
                       shapes.layer_heights(name, WATER_BOTTOM, -0.12, 0.3, 0.7),
                       lambda s, z, k: max(0.04, steps[k] + 0.7 * wobble(s, z, 2.2, 50.0) - 0.1 * z))
    y0 = min(y for _, y in EDGE) - WALL
    parts.box("SM_BO_Path_ChasmBottom", col, rock, x0, x1, y0, FAR_Y, WATER_BOTTOM - WALL, WATER_BOTTOM)
    # The water starts inside the cliff, so no gap shows along the shore.
    shore = [(x, edge_y(x) - WALL / 2) for x in span(x0, x1, 1.0)]
    parts.slab("SM_BO_Path_Water", col, water, shore + [(x1, FAR_Y), (x0, FAR_Y)], WATER_LEVEL - 0.02, WATER_LEVEL)
    parts.box("SM_BO_Path_FarWall", col, rock, x0, x1, FAR_Y, FAR_Y + WALL, WATER_BOTTOM, WALL_TOP)


def build_stones(col, rock):
    rng = random.Random("trail stones")
    line, loose = [], []
    for side in (-1, 1):
        x = X_MIN + 1.0
        while x < X_MAX - 1.0:
            x += rng.uniform(0.22, 0.5)
            in_gap = wobble(x, side * 10.0, 6.0, 70.0) < -0.25     # the line is broken in places
            if in_gap or (side < 0 and min(abs(x - m) for m in MOUTH_X) < 1.2):
                continue
            y = interpolate(TRAIL, x) + side * (STONE_LINE + rng.uniform(-0.15, 0.2))
            line.append((x, y, floor_height(x, y), rng.uniform(0.16, 0.42)))
    while len(loose) < 160:                                        # rubble on the mounds
        x, y = rng.uniform(X_MIN + 1.0, X_MAX - 1.0), 1.0 + 5.0 * rng.random() ** 1.5
        if min(abs(x - m) for m in MOUTH_X) > 1.8:
            loose.append((x, y, floor_height(x, y), rng.uniform(0.12, 0.5)))
    shapes.stones("SM_BO_Path_TrailStones", col, rock, line, chips=2)
    shapes.stones("SM_BO_Path_Rubble", col, rock, loose, chips=2)
    shapes.stones("SM_BO_Path_Boulders", col, rock,
                  [(x, y, floor_height(x, y), size) for x, y, size in BOULDERS], chips=7, flatness=0.75)


def build_dead_ends(col, rock, gravel):
    """The look-alike tunnels: rounded, turning aside, ending in rock."""
    for i, mouth in enumerate(MOUTHS[1:], start=1):
        name, x, reach = f"SM_BO_Path_DeadEnd{i}", mouth[0], abs(mouth[4]) + 1.8
        shapes.tunnel(name, col, rock, mouth_rings(mouth, span(-WALL, -WALL - DEAD_END, 1.0)), 0.5)
        parts.box(f"{name}_Floor", col, gravel, x - reach, x + reach, -WALL - DEAD_END, 0.0, -0.3, 0.0)


def build(col, mats):
    """The whole hall."""
    rock, gravel = mats["M_Blockout_Rock"], mats["M_Blockout_Floor"]
    build_floor(col, mats["M_Blockout_Trail"])
    build_walls(col, rock)
    build_water(col, rock, mats["M_Blockout_Water"])
    build_stones(col, rock)
    build_ceiling(col, rock)
    build_dead_ends(col, rock, gravel)