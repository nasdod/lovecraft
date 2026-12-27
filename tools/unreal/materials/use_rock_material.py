"""Give the rock Material Instances the M_CaveRock look, or switch them back to plain.

Run inside the Unreal editor, after a sync has created the instances:
  py "D:/lovecraft/tools/unreal/materials/use_rock_material.py" on
  py "D:/lovecraft/tools/unreal/materials/use_rock_material.py" off

One shader (M_CaveRock), one instance per place: only the values differ.
"on" also resets the values in ROCKS; copy your tuned numbers back here.
"off" changes the parent only.
"""
import sys

import unreal

PARENTS = {"on": "/Game/Materials/M_CaveRock", "off": "/Game/Materials/M_Blockout"}
INSTANCE_FOLDER = "/Game/Materials/Blockout"

WARM = (0.50, 0.45, 0.35)               # path hall, slightly yellow
GREY = (0.42, 0.42, 0.43)               # arena; must stay darker than the white creature
LAYERS = {"TileSize": 600.0, "Variation": 0.35, "Roughness": 0.85}

# instance: colours and numbers to set. Unreal's Y grows southwards, from the hall to the arena.
ROCKS = {
    "MI_Blockout_Rock": {"colors": {"Color": WARM}, "scalars": LAYERS},
    "MI_Blockout_RockPassage": {
        "colors": {"Color": WARM, "ColorFar": GREY},
        "scalars": {**LAYERS, "Desaturation": 0.8, "FadeStart": 100.0, "FadeLength": 900.0, "BlendSharpness": 8.0, "SoftSides": 1.0},
    },
    "MI_Blockout_RockArena": {
        "colors": {"Color": GREY},
        "scalars": {**LAYERS, "Desaturation": 1.0, "BlendSharpness": 8.0, "SoftSides": 1.0},
    },
    "MI_Blockout_Slab": {"colors": {}, "scalars": {}},      # the central wall keeps its own values for now
}

mel = unreal.MaterialEditingLibrary


def set_values(instance, rock):
    for parameter, rgb in rock["colors"].items():
        mel.set_material_instance_vector_parameter_value(instance, parameter, unreal.LinearColor(*rgb, 1.0))
    for parameter, value in rock["scalars"].items():
        mel.set_material_instance_scalar_parameter_value(instance, parameter, value)


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in PARENTS:
        raise SystemExit('[use_rock] usage: py "use_rock_material.py" on | off')
    parent = unreal.load_asset(PARENTS[mode])
    if parent is None:
        raise SystemExit(f"[use_rock] {PARENTS[mode]} not found")
    for name, rock in ROCKS.items():
        instance = unreal.load_asset(f"{INSTANCE_FOLDER}/{name}")
        if instance is None:
            unreal.log_warning(f"[use_rock] {name} not found, skipped: sync the scene first")
            continue
        mel.set_material_instance_parent(instance, parent)
        if mode == "on":
            set_values(instance, rock)
        mel.update_material_instance(instance)
        unreal.EditorAssetLibrary.save_loaded_asset(instance)
        unreal.log(f"[use_rock] {name} -> {PARENTS[mode]}")


main()