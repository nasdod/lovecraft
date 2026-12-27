"""Give the floor and the trail real ground textures, or switch them back to plain.

Run inside the Unreal editor, after import_textures.py has imported both sets:
  py "D:/lovecraft/tools/unreal/materials/use_ground_material.py" on
  py "D:/lovecraft/tools/unreal/materials/use_ground_material.py" off

The ground reuses M_CaveRock: a Material Instance can swap its three texture
maps, so no second master material (and no extra shader) is needed.
"on" also resets the values in GROUNDS; copy your tuned numbers back here.
"""
import sys

import unreal

ROCK = "/Game/Materials/M_CaveRock"
PLAIN = "/Game/Materials/M_Blockout"
INSTANCE_FOLDER = "/Game/Materials/Blockout"
TEXTURE_ROOT = "/Game/Textures"

# Material parameter -> suffix of the imported texture.
MAPS = {"ColorMap": "Diff", "NormalMap": "Normal", "ARMMap": "ARM"}

# instance: texture set, textured colour, plain blockout colour, scalar values
GROUNDS = {
    "MI_Blockout_Floor": {
        "set": "limestone_gravel",
        "color": (0.36, 0.35, 0.32),
        "plain": (0.55, 0.50, 0.42),
        "scalars": {"TileSize": 250.0, "Roughness": 0.95, "Variation": 0.35, "LayerWave": 0.0},
    },
    "MI_Blockout_Trail": {
        "set": "dense_sand",
        "color": (0.38, 0.28, 0.19),
        "plain": (0.70, 0.62, 0.48),
        "scalars": {"TileSize": 240.0, "Roughness": 0.95, "Variation": 0.25, "LayerWave": 0.0},
    },
}

mel = unreal.MaterialEditingLibrary


def load(path):
    asset = unreal.load_asset(path)
    if asset is None:
        raise SystemExit(f"[use_ground] {path} not found")
    return asset


def set_color(instance, rgb):
    mel.set_material_instance_vector_parameter_value(instance, "Color", unreal.LinearColor(*rgb, 1.0))


def turn_on(instance, ground, textures):
    mel.set_material_instance_parent(instance, load(ROCK))
    for parameter, texture in textures.items():
        mel.set_material_instance_texture_parameter_value(instance, parameter, texture)
    for parameter, value in ground["scalars"].items():
        mel.set_material_instance_scalar_parameter_value(instance, parameter, value)
    set_color(instance, ground["color"])


def turn_off(instance, ground):
    mel.set_material_instance_parent(instance, load(PLAIN))
    set_color(instance, ground["plain"])


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode not in ("on", "off"):
        raise SystemExit('[use_ground] usage: py "use_ground_material.py" on | off')
    # Load everything first, so a missing texture stops the script before it changes anything.
    jobs = []
    for name, ground in GROUNDS.items():
        textures = {}
        if mode == "on":
            folder = f"{TEXTURE_ROOT}/{ground['set']}/T_{ground['set']}"
            textures = {parameter: load(f"{folder}_{suffix}") for parameter, suffix in MAPS.items()}
        jobs.append((name, load(f"{INSTANCE_FOLDER}/{name}"), ground, textures))
    for name, instance, ground, textures in jobs:
        if mode == "on":
            turn_on(instance, ground, textures)
        else:
            turn_off(instance, ground)
        mel.update_material_instance(instance)
        unreal.EditorAssetLibrary.save_loaded_asset(instance)
        unreal.log(f"[use_ground] {name}: {ground['set'] if mode == 'on' else 'plain'}")


main()