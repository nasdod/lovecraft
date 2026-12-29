"""What a prop needs after its import: Blender's own shading and its materials.

Called by import_assets.py for scenes that live in a "props" folder. A prop is
not placed in the level: something in the game picks it up.
"""
import unreal

INSTANCE_FOLDER = "/Game/Materials/Props"
meshes_tool = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)


def warn(msg):
    unreal.log_warning(f"[finish_props] {msg}")


def keep_normals(mesh):
    """Use the smooth and hard edges from Blender. By default Unreal works out its own."""
    settings = meshes_tool.get_lod_build_settings(mesh, 0)
    settings.set_editor_property("recompute_normals", False)
    meshes_tool.set_lod_build_settings(mesh, 0, settings)


def slot_index(mesh, slots, slot):
    """Find a slot by name, or by its place in the list if the import renamed the slots."""
    index = mesh.get_material_index(slot)
    if index < 0 and len(mesh.get_editor_property("static_materials")) == len(slots):
        index = slots.index(slot)
    return index


def assign_materials(mesh, slots):
    """M_Lantern_Metal -> MI_Lantern_Metal. Returns how many slots stayed without a material."""
    missing = 0
    for slot in slots:
        path = f"{INSTANCE_FOLDER}/MI_{slot.removeprefix('M_')}"
        index = slot_index(mesh, slots, slot)
        if index < 0 or not unreal.EditorAssetLibrary.does_asset_exist(path):
            reason = "slot not found on the mesh" if index < 0 else f"{path} not found, run use_prop_materials.py"
            warn(f"{mesh.get_name()}, {slot}: {reason}")
            missing += 1
            continue
        mesh.set_material(index, unreal.load_asset(path))
    return missing


def run(manifest, meshes):
    missing = 0
    for entry in manifest["meshes"]:
        mesh = meshes.get(entry["name"])
        if mesh is None:
            continue
        keep_normals(mesh)
        missing += assign_materials(mesh, entry["slots"])
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)
    unreal.log(f"[finish_props] {len(meshes)} meshes ready, {missing} slot(s) without material")
    return missing