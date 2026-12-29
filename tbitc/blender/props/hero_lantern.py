"""The hero's lantern in The Beast in the Cave: the shared oil lantern, saved for this story.

Build it through manage.py (build hero_lantern). Writes hero_lantern.blend next
to this file. The shape itself is in tools\\blender\\props\\oil_lantern.py.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "tools" / "blender"))  # the shared library
from props import oil_lantern  # noqa: E402
from shapes import scene  # noqa: E402

OUT = Path(__file__).resolve().with_name("hero_lantern.blend")
SLOTS = {**oil_lantern.SLOTS, "M_Lantern_Ref": (0.85, 0.15, 0.10, 1.0)}


def main():
    scene.reset_scene()
    mats = scene.make_slots(SLOTS)
    parts = oil_lantern.build(scene.collection("HeroLantern"), mats, "HeroLantern")
    scene.fist("REF_Fist", scene.collection("ScaleRefs"), mats["M_Lantern_Ref"])   # a closed hand, for scale
    scene.save(OUT, parts)


main()