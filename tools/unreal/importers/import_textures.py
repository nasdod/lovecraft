"""Import one downloaded texture set (diffuse, normal, ARM) with the right settings.

Run inside the Unreal editor, Output Log, Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/importers/import_textures.py" "D:/lovecraft/tbitc/textures/cliff_side"

The folder name becomes the set name: /Game/Textures/cliff_side/T_cliff_side_Diff etc.
Poly Haven file names are expected: *_diff_*, *_nor_dx_*, *_arm_*.
Re-running replaces the textures.
"""
import sys
from pathlib import Path

import unreal

TEXTURE_ROOT = "/Game/Textures"

# suffix: (file pattern, sRGB, compression)
# Only the colour map is sRGB. Normal and ARM hold numbers, not colours.
MAPS = {
    "Diff": ("*_diff_*", True, unreal.TextureCompressionSettings.TC_DEFAULT),
    "Normal": ("*_nor_dx_*", False, unreal.TextureCompressionSettings.TC_NORMALMAP),
    "ARM": ("*_arm_*", False, unreal.TextureCompressionSettings.TC_MASKS),
}


def find_file(folder, pattern):
    files = sorted(folder.glob(pattern))
    if len(files) != 1:
        names = [f.name for f in files] or "nothing"
        raise SystemExit(f"[import_textures] expected one {pattern} in {folder}, found {names}")
    return files[0]


def import_file(file, dest, name):
    task = unreal.AssetImportTask()
    task.filename = str(file)
    task.destination_path = dest
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False                     # saved below, after the settings are right
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    texture = unreal.load_asset(f"{dest}/{name}")
    if not isinstance(texture, unreal.Texture2D):
        raise SystemExit(f"[import_textures] {file.name} did not import as a texture")
    return texture


def main():
    if len(sys.argv) < 2:
        raise SystemExit('[import_textures] usage: py "import_textures.py" "<texture folder>"')
    folder = Path(sys.argv[1])
    dest = f"{TEXTURE_ROOT}/{folder.name}"
    # Find all three first, so a missing map stops the script before it imports anything.
    files = {suffix: find_file(folder, spec[0]) for suffix, spec in MAPS.items()}
    for suffix, (_, srgb, compression) in MAPS.items():
        texture = import_file(files[suffix], dest, f"T_{folder.name}_{suffix}")
        texture.set_editor_property("virtual_texture_streaming", False)
        texture.set_editor_property("srgb", srgb)
        texture.set_editor_property("compression_settings", compression)
        unreal.EditorAssetLibrary.save_loaded_asset(texture)
        unreal.log(f"[import_textures] {files[suffix].name} -> {dest}/T_{folder.name}_{suffix}")


main()