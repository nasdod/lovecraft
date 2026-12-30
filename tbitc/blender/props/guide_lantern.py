"""The guide's lantern in The Beast in the Cave: the shared signal lamp, saved for this story.

Build it through manage.py (build guide_lantern). Writes guide_lantern.blend next
to this file. The shape itself is in tools\\blender\\props\\bullseye_lantern.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "blender"))  # the shared library
from props import bullseye_lantern  # noqa: E402
from shapes import scene  # noqa: E402

OUT = Path(__file__).resolve().with_name("guide_lantern.blend")
SLOTS = {**bullseye_lantern.SLOTS, "M_Lantern_Ref": (0.85, 0.15, 0.10, 1.0)}


def main():
    scene.reset_scene()
    mats = scene.make_slots(SLOTS)
    parts = bullseye_lantern.build(scene.collection("GuideLantern"), mats, "GuideLantern")
    scene.fist("REF_Fist", scene.collection("ScaleRefs"), mats["M_Lantern_Ref"])   # a closed hand, for scale
    scene.save(OUT, parts)


main()