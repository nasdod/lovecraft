"""Small helpers for building a material graph from Python. Used by the make_* scripts here."""
import unreal

FOLDER = "/Game/Materials"
mel = unreal.MaterialEditingLibrary


def empty_material(name):
    path = f"{FOLDER}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        mat = unreal.load_asset(path)
        for _ in range(20):                  # some engine versions skip nodes in one pass
            if mel.get_num_material_expressions(mat) == 0:
                break
            mel.delete_all_material_expressions(mat)
        return mat
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    return tools.create_asset(name, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def node(mat, kind, x, y, **settings):
    made = mel.create_material_expression(mat, kind, x, y)
    for name, value in settings.items():
        made.set_editor_property(name, value)
    return made


def number(mat, name, value, y):
    return node(mat, unreal.MaterialExpressionScalarParameter, -700, y, parameter_name=name, default_value=value)


def link(source, target, pin=""):
    if not mel.connect_material_expressions(source, "", target, pin):
        raise RuntimeError(f"[material_graph] could not connect {source.get_name()} to pin '{pin}'")


def output(source, prop):
    if not mel.connect_material_property(source, "", prop):
        raise RuntimeError(f"[material_graph] could not connect {source.get_name()} to {prop}")


def finish(mat, name):
    """Compile, save, and say in the log how it went."""
    errors = mel.recompile_material(mat) or []
    for error in errors:
        unreal.log_error(f"[material_graph] {name}: {error}")
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    unreal.log(f"[material_graph] built {name}, {len(errors)} compile error(s)")