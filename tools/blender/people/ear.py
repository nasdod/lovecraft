"""An ear with its rolled rim, inner fold, bowl and lobe. head.py melts one into each side of the head.

Drawn once on a flat page and then turned into place. On the page: x towards the
back of the head, y up, z away from the head. The sizes are an ordinary man's.
"""
import math

from mathutils import Matrix, Vector

from shapes.curves import smooth_path
from shapes.flesh import ball
from shapes.mesh import new_bmesh
from shapes.solid import rod

RIM = [(-0.0085, 0.0045, -0.001), (-0.0125, 0.0140, 0.001), (-0.0105, 0.0240, 0.003),
       (-0.0020, 0.0305, 0.004), (0.0080, 0.0290, 0.005), (0.0150, 0.0210, 0.006), (0.0170, 0.0090, 0.006),
       (0.0155, -0.0030, 0.005), (0.0110, -0.0140, 0.004), (0.0050, -0.0220, 0.002)]
FOLD = [(-0.0010, 0.0205, 0.002), (0.0060, 0.0150, 0.004), (0.0092, 0.0060, 0.005), (0.0080, -0.0050, 0.005),
        (0.0020, -0.0135, 0.003), (-0.0040, -0.0140, 0.001)]
RIM_THICK, FOLD_THICK, SKIN_THICK = 0.0030, 0.0026, 0.0021
BOWL = Vector((-0.0030, 0.0000, -0.0020))                  # the deepest point; the skin runs from here to the rim
ROUND = [                                                  # (centre, radii)
    ((0.0010, -0.0230, 0.0010), (0.0080, 0.0095, 0.0038)),       # lobe
    ((-0.0050, 0.0000, -0.0095), (0.0110, 0.0230, 0.0100)),      # the root, sunk into the head
]


def ear(spot, side, size=1.0, tilt=10.0, away=24.0):
    """The parts of one ear, overlapping and not melted yet. spot: the middle of its front half, on the skin.

    side: 1 = his left. tilt: degrees the top leans back. away: degrees the back edge stands off the head.
    """
    page = new_bmesh()
    rim = smooth_path([Vector(p) for p in RIM], 6)
    rod(page, rim, RIM_THICK, 0, sides=12)
    rod(page, smooth_path([Vector(p) for p in FOLD], 6), FOLD_THICK, 0, sides=12)
    for p in rim:                                          # close spokes: one skin behind rim and fold, without gaps
        rod(page, [p, p.lerp(BOWL, 0.5) - Vector((0, 0, 0.001)), BOWL], SKIN_THICK, 0, sides=8)
    for centre, radii in ROUND:
        ball(page, centre, radii)
    lean = Matrix.Rotation(math.radians(-tilt), 4, "Z")
    # The page's x, y, z become: back (+Y), up (+Z) and out of the head (+X for his left ear).
    stand = Matrix(((0, 0, side, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))
    swing = Matrix.Rotation(math.radians(-side * away), 4, "Z")
    page.transform(Matrix.Translation(spot) @ swing @ stand @ lean @ Matrix.Scale(size, 4))
    if side < 0:
        for face in page.faces:                            # the mirrored one came out inside out
            face.normal_flip()
    return page