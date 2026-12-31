"""Makes Material Instances from a table of values. Used by the use_*_materials.py scripts."""
import unreal

MASTERS = "/Game/Materials"
mel = unreal.MaterialEditingLibrary


def instance(name, folder):
    path = f"{folder}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    return tools.create_asset(name, folder, unreal.MaterialInstanceConstant,
                              unreal.MaterialInstanceConstantFactoryNew())


def apply(looks, folder):
    """looks: {instance name: (master, Color or None, {parameter: value})}. Missing instances are created.

    A value is a number, a colour (three numbers) or the path of a texture.
    """
    for name, (master, rgb, numbers) in looks.items():
        parent = unreal.load_asset(f"{MASTERS}/{master}")
        if parent is None:
            raise SystemExit(f"[materials] {master} not found: run its make_ script in materials/generate first")
        mi = instance(name, folder)
        mel.set_material_instance_parent(mi, parent)
        if rgb:
            mel.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*rgb, 1.0))
        for parameter, value in numbers.items():
            if isinstance(value, tuple):     # a second colour, for example GrimeColor
                mel.set_material_instance_vector_parameter_value(mi, parameter, unreal.LinearColor(*value, 1.0))
            elif isinstance(value, str):
                texture = unreal.load_asset(value)
                if texture is None:
                    raise SystemExit(f"[materials] {value} not found: run importers/import_textures.py for it first")
                mel.set_material_instance_texture_parameter_value(mi, parameter, texture)
            else:
                mel.set_material_instance_scalar_parameter_value(mi, parameter, value)
        mel.update_material_instance(mi)
        unreal.EditorAssetLibrary.save_loaded_asset(mi)
        unreal.log(f"[materials] {name} -> {master}")