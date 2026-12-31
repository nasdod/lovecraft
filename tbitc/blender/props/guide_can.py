"""The guide's tin can in The Beast in the Cave: it hangs on a strap at his side.

Build it through manage.py (build guide_can). Writes guide_can.blend next
to this file. The shape itself is in tools\\blender\\props\\tin_can.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "blender"))  # the shared library
from props import tin_can  # noqa: E402
from shapes import scene  # noqa: E402

OUT = Path(__file__).resolve().with_name("guide_can.blend")
SLOTS = {**tin_can.SLOTS, "M_TinCan_Ref": (0.85, 0.15, 0.10, 1.0)}


def main():
    scene.reset_scene()
    mats = scene.make_slots(SLOTS)
    part = tin_can.build(scene.collection("GuideCan"), mats, "GuideCan")
    scene.fist("REF_Fist", scene.collection("ScaleRefs"), mats["M_TinCan_Ref"])   # a closed hand, for scale
    scene.save(OUT, [part])


main()