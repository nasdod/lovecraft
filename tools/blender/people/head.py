"""A person's head, neck and short hair, made from that person's own numbers.

Faces are never shown in the games, so a head has the right outline (brow,
nose, jaw, ears) but no eyes. Ears are in ear.py, hands in hand.py.
"""
import math

import bmesh
import bpy
from mathutils import Vector

from people.ear import ear
from shapes.cloth import Wrap, cloth
from shapes.curves import blend, steps
from shapes.flesh import add_rows, ball, close_top, melt, split
from shapes.mesh import new_bmesh
from shapes.solid import rod


def _nose(bm, ridge):
    """ridge: [(point, radius)] from the brow to under the tip. The space behind it is filled down to the face."""
    rod(bm, [p for p, _ in ridge], [r for _, r in ridge], 0)
    points, radii = [Vector(p) for p, _ in ridge], [r for _, r in ridge]
    for a, b, ra, rb in zip(points, points[1:], radii, radii[1:]):
        for t in (0.0, 0.33, 0.67, 1.0):
            r = ra + (rb - ra) * t
            ball(bm, a.lerp(b, t) + Vector((0, 0.014, 0)), (r * 1.05, 0.020, r * 1.10))
    tip, wide = points[-2], radii[-2]
    for side in (1, -1):
        ball(bm, tip + Vector((side * wide * 0.78, 0.015, -0.003)), (wide * 0.62, 0.013, wide * 0.72))    # nostrils
    ball(bm, tip + Vector((0, 0.002, 0.001)), wide * 1.12)                    # a round tip


def _add(bm, part):
    """Move everything of one open bmesh into another."""
    mesh = bpy.data.meshes.new("part")
    part.to_mesh(mesh)
    part.free()
    bm.from_mesh(mesh)
    bpy.data.meshes.remove(mesh)


def _taut(balls):
    """One skin pulled tight over balls, so there are no hollows between them: the jaw."""
    part = new_bmesh()
    for centre, radii in balls:
        ball(part, centre, radii)
    made = bmesh.ops.convex_hull(part, input=part.verts[:])
    inside = {v for v in made["geom_interior"] + made["geom_unused"] if isinstance(v, bmesh.types.BMVert)}
    bmesh.ops.delete(part, geom=list(inside), context="VERTS")
    return part


def head_and_neck(balls, jaw, nose, neck, cut, bends, ears):
    """One skin from the crown down into the shirt, ears included, cut level at `cut`: (head, neck).

    balls: [(centre, radii)] that melt into one head. jaw: the same, under one tight flat skin.
    nose, neck: [(point, radius)]. bends: heights that get a row of points, so the neck bends softly.
    ears: (where his left one sits, size).
    The neck belongs to the body and is closed on top, so nothing is hollow under
    the collar when the head is hidden from the first-person camera.
    """
    bm = new_bmesh()
    for centre, radii in balls:
        ball(bm, centre, radii)
    _add(bm, _taut(jaw))
    _nose(bm, nose)
    rod(bm, [p for p, _ in neck], [r for _, r in neck], 0, sides=24)
    skin = melt(bm, voxel=0.0035, smooth=20, faces=40000)
    # The ears are too fine for that soft first melt, so they join in a second, sharper one.
    (x, y, z), size = ears
    for side in (1, -1):
        _add(skin, ear((side * x, y, z), side, size))
    skin = melt(skin, voxel=0.0011, smooth=5, faces=12000)
    add_rows(skin, bends)
    above, below = split(skin, cut)
    close_top(below, cut)
    return above, below


def short_hair(bm, slot, table, edge, start=76, thickness=0.006):
    """Temples, sides behind the ears, nape, and the crown for when the hat is off.

    table: {height: (half width, front, back)} of the hair, its top row last.
    edge: {degrees from the front: height of the lower edge}. start: degrees where the sideburns begin.
    """
    wrap, top = Wrap(table, square=2.0), max(table)
    start = math.radians(start)

    def lower(a):
        return blend(edge, 180 - abs(math.degrees(a) - 180))
    angles = steps(start, 2 * math.pi - start, 48)

    def out(a, t):
        """The hair gets thin towards its edges and ends in the skin, not in a step."""
        hem, temple = max(0.0, 1 - t / 0.12), max(0.0, 1 - (math.pi - abs(a - math.pi) - start) / 0.20)
        return -0.0060 * hem * hem - 0.0130 * temple * temple
    cloth(bm, [[wrap.at(a, lower(a) + (top - 0.045 - lower(a)) * t, out(a, t)) for a in angles]
               for t in (0.0, 0.03, 0.07, 0.13, 0.25, 0.4, 0.55, 0.7, 0.85, 1.0)], slot, thickness)
    # The crown: closed all round, combed back from a hairline high on the forehead.
    full = steps(0.0, 2 * math.pi, 49)[:-1]
    cloth(bm, [[wrap.at(a, top - low + 0.016 * (0.5 + 0.5 * math.cos(a)) * low / 0.060,
                        0.0015 * math.sin(a * 24 + (top - low) * 90)) for a in full]
               for low in (0.060, 0.048, 0.036, 0.025, 0.015, 0.008, 0.003, 0.0)], slot, 0.004, closed=True)