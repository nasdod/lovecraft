"""The dark passage: from the path hall's real mouth down to the arena.

Tight and uneven, on loose gravel. It winds down southwards, opens into a small
chamber with three ways on (west and south are dead ends, east is the real
one), then drops again to the arena. The bend cuts off the path's light.

Everything is carved out of one block of rock, so the tunnels join without
gaps. Same origin as patch_blockout.py: the passage mouth, at the hall's south
wall (y = 0). z = 0 is the hall floor; south is -Y, east is +X.
"""
import math
import random

import blockout_parts as parts
import path_hall
import rock_shapes as shapes
from rock_shapes import curve, nearest, smoothstep, wobble

WALL = path_hall.WALL
EXIT = (14.0, -13.0, -8.0)              # where the arena begins: x, y, floor height
FORK = (0.6, -11.6, -3.7)               # middle of the chamber

# Floor points (x, y, z) along the middle of each tunnel; the line bends softly through them.
MAIN = ((0.0, 0.5, 0.0), (0.0, -0.6, 0.0), (-0.3, -3.2, -0.9), (0.5, -6.2, -2.1), (0.1, -9.2, -3.2), FORK,
        (3.0, -13.4, -4.1), (6.2, -12.7, -5.4), (9.6, -13.5, -6.9), (12.3, -13.0, -7.95), (14.5, -13.0, -8.0))
WEST = (FORK, (-2.0, -12.3, -3.65), (-5.0, -12.2, -3.3), (-7.4, -13.8, -3.0))
SOUTH = (FORK, (0.4, -14.4, -3.8), (0.3, -17.2, -4.3), (1.6, -19.8, -4.7))

# Sizes: metres along the tunnel, width, height, lean of the top. It squeezes and opens.
MOUTH_W, MOUTH_H = path_hall.PASSAGE_FIT
MAIN_SIZE = ((1.0, MOUTH_W, MOUTH_H, 0.15), (1.8, MOUTH_W * 1.03, MOUTH_H * 1.03, 0.15), (4.0, 2.1, 2.5, 0.35),
             (6.6, 1.5, 2.15, -0.1), (9.2, 1.9, 2.4, -0.4), (12.4, 3.1, 3.0, 0.0), (15.6, 2.1, 2.5, 0.3),
             (18.5, 1.45, 2.3, 0.3), (21.5, 2.1, 2.1, -0.2), (24.5, 1.85, 2.3, 0.0))
WEST_SIZE = ((0.0, 2.2, 1.9, 0.0), (3.0, 2.2, 1.55, 0.2), (9.0, 1.6, 1.3, 0.3))     # low, stoop to enter
SOUTH_SIZE = ((0.0, 1.5, 2.8, 0.0), (3.0, 1.15, 2.9, 0.5), (9.0, 0.8, 2.2, 0.7))    # a tall leaning crack
ROUGH = 0.15    
WEAR, WEAR_REACH = 0.12, 3.6                        # how uneven the rock is
RING_STEP = 0.6                         # metres between cross-sections: larger = more low poly

# Gravel
FLOOR_REACH = 2.3                       # ground this far from the middle line; its edges hide in the rock
FLOOR_STEP = 0.25
FLOOR_BUMPS = 0.07
FLOOR_BANK = 0.16                       # gravel piled up against the walls
FLOOR_DEPTH = 0.5

STONES = 70                             # small loose stones, mostly along the walls
THRESHOLD = 45                          # pebbles at the mouth, where the hall's sand meets the gravel
FALLEN = ((-0.95, -3.9, 0.5), (1.25, -6.9, 0.42), (-0.75, -10.6, 0.75), (1.9, -11.0, 0.55),
          (-0.6, -13.1, 0.6), (5.0, -12.3, 0.4), (10.6, -14.1, 0.5))    # x, y, size

# The rock around it all, as seen from above. Clear of the hall's dead ends and the arena.
BLOCK = ((-3.2, -WALL), (3.2, -WALL), (3.2, -9.2), (13.0, -9.2), (13.0, -17.0), (4.6, -17.0),
         (4.6, -22.5), (-2.6, -22.5), (-2.6, -17.0), (-10.0, -17.0), (-10.0, -9.2), (-3.2, -9.2))
BLOCK_BOTTOM, BLOCK_TOP = -10.0, 4.0

EYE = 1.7
CAMERAS = {"CAM_12a_PassageDown": ((0.0, -1.3, -0.15 + EYE), (72.0, 0.0, 180.0)), "CAM_12b_Fork": ((0.2, -9.4, -3.25 + EYE), (80.0, 0.0, 190.0))}

LINES = [curve(line, 0.15) for line in (MAIN, WEST, SOUTH)]


def floor_height(x, y):
    """Gravel height: follows the tunnels, blending where they meet. Level at both ends."""
    near = [nearest(line, x, y) for line in LINES]
    weights = [1.0 / (d * d + 0.05) ** 2 for d, _ in near]
    z = sum(w * h for w, (_, h) in zip(weights, near)) / sum(weights)
    off = min(d for d, _ in near)
    bumps = FLOOR_BUMPS * (wobble(x, y, 1.6, 200.0) + 0.5 * wobble(x, y, 0.7, 201.0))
    bank = FLOOR_BANK * smoothstep(0.4, 1.2, off)
    ends = smoothstep(0.0, 1.5, -y) * smoothstep(0.0, 1.5, EXIT[0] - WALL - x)
    return z + (bumps + bank) * ends


def on_floor(x, y):
    return min(nearest(line, x, y)[0] for line in LINES) < FLOOR_REACH


def build_rock(col, rock):
    block = parts.slab("SM_BO_Passage_Rock", col, rock, BLOCK, BLOCK_BOTTOM, BLOCK_TOP)
    seed = path_hall.MOUTHS[0][5]       # the hall mouth's own outline carries on into the passage
    for line, sizes, shape in ((MAIN, MAIN_SIZE, seed), (WEST, WEST_SIZE, 52.0), (SOUTH, SOUTH_SIZE, 67.0)):
        start = -line[0][1] if line is MAIN else 0.0
        shapes.carve(block, shapes.tunnel_rings(shape, curve(line, RING_STEP), sizes, rough=ROUGH, start=start))
    shapes.wear_edges(block, FORK, WEAR_REACH, WEAR)


def build_floor(col, gravel):
    x0, x1 = -10.0, EXIT[0] - WALL
    shapes.ground_patch("SM_BO_Passage_Floor", col, gravel, x0, x1, -22.0, 0.0, FLOOR_STEP,
                        on_floor, floor_height, FLOOR_DEPTH)


def build_stones(col, rock):
    rng = random.Random("passage stones")
    line, loose = LINES[0], []
    while len(loose) < STONES:
        x, y, _ = rng.choice(line)
        angle, off = rng.uniform(0.0, math.tau), rng.uniform(0.35, 0.95)
        x, y = x + math.cos(angle) * off, y + math.sin(angle) * off
        if y < -0.2 and x < EXIT[0] - WALL and nearest(line, x, y)[0] > 0.35:      # keep the middle walkable
            loose.append((x, y, floor_height(x, y), rng.uniform(0.06, 0.2)))
    for _ in range(THRESHOLD):
        x, y = rng.uniform(-0.85, 0.85), rng.uniform(-0.45, 0.35)
        loose.append((x, y, floor_height(x, y), rng.uniform(0.04, 0.13)))
    shapes.stones("SM_BO_Passage_Stones", col, rock, loose, chips=2)
    shapes.stones("SM_BO_Passage_Fallen", col, rock,
                  [(x, y, floor_height(x, y), size) for x, y, size in FALLEN], chips=6, flatness=0.7)


def build(col, mats):
    """The whole passage."""
    rock = mats["M_Blockout_RockPassage"]
    build_rock(col, rock)
    build_floor(col, mats["M_Blockout_Floor"])
    build_stones(col, rock)