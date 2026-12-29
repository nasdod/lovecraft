"""The look of every character material: one Material Instance per Blender slot.

Run inside the Unreal editor, after make_prop_materials.py:
  py "D:/lovecraft/tools/unreal/materials/use_character_materials.py"

M_Hero_Jacket in Blender becomes MI_Hero_Jacket in /Game/Materials/Characters.
The values in LOOKS are set again on every run, so copy numbers you tuned by
hand back here. Plain colours for now: no weave, no skin texture.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import material_instances  # noqa: E402

FOLDER = "/Game/Materials/Characters"


def solid(rgb, roughness):
    return "M_PropSolid", rgb, {"Roughness": roughness, "Metallic": 0.0}


# Cloth is lighter than in Blender: in the lantern's orange light dark blue turns black.
LOOKS = {
    "MI_Hero_Jacket": solid((0.050, 0.068, 0.110), 0.95),      # faded deep blue
    "MI_Hero_Waistcoat": solid((0.17, 0.110, 0.045), 0.90),    # muted mustard
    "MI_Hero_Trousers": solid((0.120, 0.100, 0.080), 0.95),    # grey-brown
    "MI_Hero_Linen": solid((0.60, 0.55, 0.46), 0.90),
    "MI_Hero_Leather": solid((0.05, 0.025, 0.015), 0.50),
    "MI_Hero_Sole": solid((0.02, 0.015, 0.012), 0.80),
    "MI_Hero_Felt": solid((0.075, 0.056, 0.040), 0.95),
    "MI_Hero_Ribbon": solid((0.015, 0.012, 0.010), 0.55),
    "MI_Hero_Horn": solid((0.04, 0.025, 0.015), 0.35),         # buttons
    "MI_Hero_Skin": solid((0.58, 0.36, 0.26), 0.55),
    "MI_Hero_Nails": solid((0.66, 0.45, 0.36), 0.35),
    "MI_Hero_Hair": solid((0.035, 0.020, 0.012), 0.60),
}

importlib.reload(material_instances).apply(LOOKS, FOLDER)