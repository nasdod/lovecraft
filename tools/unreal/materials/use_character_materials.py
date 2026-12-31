"""The look of every character material: one Material Instance per Blender slot.

Run inside the Unreal editor, after make_prop_materials.py and make_cloth_material.py:
  py "D:/lovecraft/tools/unreal/materials/use_character_materials.py"

M_Hero_Jacket in Blender becomes MI_Hero_Jacket in /Game/Materials/Characters.
The values in LOOKS are set again on every run, so copy numbers you tuned by
hand back here. Skin, soles and metal are plain colours; the rest is M_Cloth.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import material_instances  # noqa: E402

FOLDER = "/Game/Materials/Characters"


def solid(rgb, roughness):
    return "M_PropSolid", rgb, {"Roughness": roughness, "Metallic": 0.0}


def cloth(texture_set, rgb, tile, **numbers):
    """tile: cm of cloth for one repeat of the texture. numbers: see generate/make_cloth_material.py."""
    path = f"/Game/Textures/{texture_set}/T_{texture_set}_"
    return "M_Cloth", rgb, {"ColorMap": path + "Diff", "NormalMap": path + "Normal", "ARMMap": path + "ARM",
                            "TileSize": tile, **WOOL, **numbers}


# What every M_Cloth starts from; cloth() can change each number.
WOOL = {"Threads": 1.0, "Wear": 0.3, "NormalStrength": 1.0, "Fuzz": 0.5, "Roughness": 0.92}
LEATHER = {"Threads": 0.8, "Wear": 0.5, "Fuzz": 0.0}
HAIR = {"Threads": 1.0, "Wear": 0.0, "Fuzz": 0.3, "Roughness": 0.62}

# Bluer than they should look: the lamp takes the blue out again.
LOOKS = {
    "MI_Hero_Jacket": cloth("cloth_tweed", (0.050, 0.068, 0.110), 5.0),                       # faded deep blue tweed
    "MI_Hero_Waistcoat": cloth("cloth_twill", (0.17, 0.110, 0.045), 3.5, Wear=0.15),          # muted mustard
    "MI_Hero_Trousers": cloth("cloth_twill", (0.120, 0.100, 0.080), 4.0),                     # grey-brown
    "MI_Hero_Linen": cloth("cloth_linen", (0.60, 0.55, 0.46), 4.0, Wear=0.08, Fuzz=0.1),
    "MI_Hero_Leather": cloth("leather_worn", (0.05, 0.025, 0.015), 5.0, Roughness=0.50, **LEATHER),
    "MI_Hero_Sole": solid((0.02, 0.015, 0.012), 0.80),
    "MI_Hero_Felt": cloth("cloth_linen", (0.075, 0.056, 0.040), 2.5, Threads=0.4, NormalStrength=0.35, Wear=0.4),
    "MI_Hero_Ribbon": cloth("cloth_linen", (0.015, 0.012, 0.010), 2.5, Fuzz=0.1, Roughness=0.55),
    "MI_Hero_Horn": solid((0.04, 0.025, 0.015), 0.35),         # buttons
    "MI_Hero_Skin": solid((0.58, 0.36, 0.26), 0.55),
    "MI_Hero_Nails": solid((0.66, 0.45, 0.36), 0.35),
    "MI_Hero_Hair": cloth("hair_combed", (0.035, 0.020, 0.012), 7.0, **HAIR),

    "MI_Guide_Jacket": cloth("cloth_linen", (0.055, 0.060, 0.075), 6.5, Wear=0.7),            # worn brown-grey canvas
    "MI_Guide_Shirt": cloth("cloth_linen", (0.260, 0.290, 0.370), 4.5, Wear=0.25, Fuzz=0.1),  # white once
    "MI_Guide_Trousers": cloth("cloth_twill", (0.070, 0.085, 0.120), 4.8, Wear=0.6),          # washed-out grey
    "MI_Guide_Leather": cloth("leather_worn", (0.020, 0.018, 0.020), 5.0, Roughness=0.55, **LEATHER),   # belt, strap, holster
    "MI_Guide_Boots": cloth("leather_worn", (0.028, 0.026, 0.030), 6.0, Roughness=0.65, **LEATHER),     # dry, often greased
    "MI_Guide_Thread": solid((0.090, 0.085, 0.085), 0.90),     # seams and laces
    "MI_Guide_Sole": solid((0.012, 0.012, 0.014), 0.80),
    "MI_Guide_Buckle": solid((0.090, 0.100, 0.140), 0.40),     # and eyelets, boot nails
    "MI_Guide_Cap": cloth("cloth_tweed", (0.035, 0.038, 0.048), 5.0, Wear=0.5),
    "MI_Guide_Horn": solid((0.030, 0.026, 0.026), 0.35),       # buttons
    "MI_Guide_Skin": solid((0.330, 0.250, 0.220), 0.60),
    "MI_Guide_Nails": solid((0.360, 0.290, 0.260), 0.40),
    "MI_Guide_Hair": cloth("hair_combed", (0.120, 0.130, 0.160), 7.0, **HAIR),                # going grey
}

importlib.reload(material_instances).apply(LOOKS, FOLDER)