"""The guide's revolver in The Beast in the Cave: he draws it and lets it fall, unused.

Build it through manage.py (build guide_revolver). Writes guide_revolver.blend next
to this file. The shape itself is in tools\\blender\\props\\revolver.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "blender"))  # the shared library
from props import revolver  # noqa: E402
from shapes import scene  # noqa: E402

OUT = Path(__file__).resolve().with_name("guide_revolver.blend")
SLOTS = {**revolver.SLOTS, "M_Revolver_Ref": (0.85, 0.15, 0.10, 1.0)}


def main():
    scene.reset_scene()
    mats = scene.make_slots(SLOTS)
    part = revolver.build(scene.collection("GuideRevolver"), mats, "GuideRevolver")
    scene.fist("REF_Fist", scene.collection("ScaleRefs"), mats["M_Revolver_Ref"])   # a closed hand, for scale
    scene.save(OUT, [part])


main()