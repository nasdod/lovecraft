"""Import an export folder (FBX files + manifest.json) into the open Unreal level.

Run inside the Unreal editor, from the Output Log with the Cmd box set to "Cmd":
  py "D:/lovecraft/tools/unreal/importers/import_assets.py" "D:/lovecraft/tbitc/export/blockout" [Arena]
The optional last word limits it to one collection or one mesh by name.
Usually you run it through tools/pipeline/manage.py, which calls run().

What it does, in order:
  1. Imports every FBX in the manifest as a Static Mesh into
     /Game/Cave/<export name>/<collection>/ (re-running replaces them).
  2. Makes one Material Instance per Blender slot name, e.g. M_Blockout_Rock
     -> /Game/Materials/Blockout/MI_Blockout_Rock, parented to the master
     /Game/Materials/M_Blockout (built by hand), and assigns it by slot name.
     Unreal owns the look: the script only sets a starting Color/Roughness
     the first time an instance is created, never overwrites your changes.
  3. Places every mesh in the level at (0, 0, 0), in Outliner folders by
     collection, tagged so a re-run removes the old copies first.
  4. Checks each imported mesh's size against the manifest (Blender metres
     x 100 = Unreal centimetres) and reports anything off.

Cameras in the manifest are not placed yet; that is a separate script.
Needs the Python Editor Script Plugin.
"""
import importlib
import json
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import finish_props  # noqa: E402

MASTER_MATERIAL = "/Game/Materials/M_Blockout"
INSTANCE_FOLDER = "/Game/Materials/Blockout"
MESH_ROOT = "/Game/Cave"
PROP_ROOT = "/Game/Props"
ACTOR_TAG = "blender_import"
SIZE_TOLERANCE = 0.02          # 2 %: FBX round-off is far smaller; a scale bug is 100x

# Starting look per slot, used only when an instance is first created.
START_LOOK = {
    "M_Blockout_Rock": ((0.45, 0.45, 0.47), 0.85),
    "M_Blockout_Floor": ((0.55, 0.50, 0.42), 0.9),
    "M_Blockout_Trail": ((0.70, 0.62, 0.48), 0.9),
    "M_Blockout_Slab": ((0.62, 0.62, 0.64), 0.8),
    "M_Blockout_Water": ((0.05, 0.12, 0.12), 0.05),
}

asset_tools = unreal.AssetToolsHelpers.get_asset_tools()
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
mat_lib = unreal.MaterialEditingLibrary


def log(msg):
    unreal.log(f"[import_assets] {msg}")


def warn(msg):
    unreal.log_warning(f"[import_assets] {msg}")


def read_manifest(folder):
    path = folder / "manifest.json"
    if not path.is_file():
        raise SystemExit(f"[import_assets] no manifest.json in {folder}")
    return json.loads(path.read_text(encoding="utf-8"))


def import_meshes(folder, manifest, dest_root):
    """One import task per FBX; returns {mesh name: StaticMesh}."""
    tasks = []
    for entry in manifest["meshes"]:
        options = unreal.FbxImportUI()
        options.import_mesh = True
        options.import_materials = False       # Unreal owns materials
        options.import_textures = False
        options.import_animations = False
        options.import_as_skeletal = False
        options.static_mesh_import_data.combine_meshes = True
        options.static_mesh_import_data.generate_lightmap_u_vs = False  # Lumen needs no lightmaps
        options.static_mesh_import_data.auto_generate_collision = False  # fixed cameras, no collision

        task = unreal.AssetImportTask()
        task.filename = str(folder / entry["file"])
        task.destination_path = f"{dest_root}/{entry['collection'] or 'Misc'}"
        task.destination_name = entry["name"]
        task.automated = True
        task.replace_existing = True
        task.save = True
        task.options = options
        tasks.append(task)
    asset_tools.import_asset_tasks(tasks)

    meshes = {}
    for entry, task in zip(manifest["meshes"], tasks):
        path = f"{task.destination_path}/{entry['name']}.{entry['name']}"
        mesh = unreal.load_asset(path)
        if isinstance(mesh, unreal.StaticMesh):
            meshes[entry["name"]] = mesh
        else:
            warn(f"{entry['name']}: not found as a Static Mesh after import ({path})")
    return meshes


def material_instance(slot, master):
    """MI_<slot without M_> under INSTANCE_FOLDER; created once, then reused."""
    name = "MI_" + slot[2:] if slot.startswith("M_") else "MI_" + slot
    path = f"{INSTANCE_FOLDER}/{name}"
    if unreal.EditorAssetLibrary.does_asset_exist(path):
        return unreal.load_asset(path)
    mi = asset_tools.create_asset(name, INSTANCE_FOLDER, unreal.MaterialInstanceConstant,
                                  unreal.MaterialInstanceConstantFactoryNew())
    mat_lib.set_material_instance_parent(mi, master)
    colour, rough = START_LOOK.get(slot, ((0.5, 0.5, 0.5), 0.8))
    mat_lib.set_material_instance_vector_parameter_value(mi, "Color", unreal.LinearColor(*colour, 1.0))
    mat_lib.set_material_instance_scalar_parameter_value(mi, "Roughness", rough)
    unreal.EditorAssetLibrary.save_loaded_asset(mi)
    log(f"created {path}")
    return mi


def assign_materials(manifest, meshes):
    master = unreal.load_asset(MASTER_MATERIAL)
    if master is None:
        warn(f"master material {MASTER_MATERIAL} not found: meshes keep their default material")
        return
    cache = {}
    for entry in manifest["meshes"]:
        mesh = meshes.get(entry["name"])
        if mesh is None:
            continue
        for slot in entry["slots"]:
            index = mesh.get_material_index(slot)
            if index < 0:
                index = 0 if len(entry["slots"]) == 1 else -1
            if index < 0:
                warn(f"{entry['name']}: slot {slot} not found on the imported mesh")
                continue
            mi = cache.get(slot) or cache.setdefault(slot, material_instance(slot, master))
            mesh.set_material(index, mi)
        unreal.EditorAssetLibrary.save_loaded_asset(mesh)


def select_entries(manifest, only):
    """Manifest entries for one collection or mesh name, or all of them."""
    if not only:
        return manifest["meshes"]
    picked = [m for m in manifest["meshes"] if only in (m["name"], m["collection"])]
    if not picked:
        raise SystemExit(f"[import_assets] no mesh or collection named {only} in the manifest")
    return picked


def place_in_level(manifest, meshes, group, only=None):
    names = {m["name"] for m in manifest["meshes"]}
    whole = set() if only in names else {f"{group}/{m['collection'] or 'Misc'}" for m in manifest["meshes"]}
    old = [a for a in actors.get_all_level_actors()
           if a.actor_has_tag(f"{ACTOR_TAG}:{group}")
           and (a.get_actor_label() in names or str(a.get_folder_path()) in whole)]
    for actor in old:
        actors.destroy_actor(actor)
    for entry in manifest["meshes"]:
        mesh = meshes.get(entry["name"])
        if mesh is None:
            continue
        actor = actors.spawn_actor_from_object(mesh, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
        actor.set_actor_label(entry["name"])
        actor.set_folder_path(f"{group}/{entry['collection'] or 'Misc'}")
        actor.tags = [unreal.Name(ACTOR_TAG), unreal.Name(f"{ACTOR_TAG}:{group}")]
    log(f"placed {len(meshes)} actors (removed {len(old)} old ones)")


def check_sizes(manifest, meshes):
    """Blender size in metres x 100 should equal the Unreal size in cm."""
    bad = 0
    for entry in manifest["meshes"]:
        mesh = meshes.get(entry["name"])
        if mesh is None:
            continue
        box = mesh.get_bounding_box()
        got = [box.max.x - box.min.x, box.max.y - box.min.y, box.max.z - box.min.z]
        want = [(hi - lo) * 100.0 for lo, hi in zip(entry["min_m"], entry["max_m"])]
        for g, w, axis in zip(got, want, "XYZ"):
            if abs(g - w) > max(1.0, w * SIZE_TOLERANCE):
                warn(f"{entry['name']}: size {axis} is {g:.0f} cm, expected {w:.0f} cm")
                bad += 1
                break
    return bad


def run(folder, only=None):
    """Import everything in `folder`'s manifest, or just one collection/mesh."""
    folder = Path(folder)
    manifest = read_manifest(folder)
    manifest = dict(manifest, meshes=select_entries(manifest, only))
    group = folder.name                                   # e.g. "blockout"
    is_prop = manifest.get("area") == "props"
    dest_root = PROP_ROOT if is_prop else f"{MESH_ROOT}/{group.capitalize()}"   # /Game/Cave/Blockout

    meshes = import_meshes(folder, manifest, dest_root)
    if is_prop:
        importlib.reload(finish_props).run(manifest, meshes)
    else:
        assign_materials(manifest, meshes)
        place_in_level(manifest, meshes, group, only)
    bad = check_sizes(manifest, meshes)
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(save_map_packages=True, save_content_packages=True)
    total = len(manifest["meshes"])
    log(f"done: {len(meshes)}/{total} meshes imported, {bad} size problem(s)")
    return bad == 0 and len(meshes) == total


def main():
    if len(sys.argv) < 2:
        raise SystemExit('[import_assets] usage: py "import_assets.py" "<export folder>" [collection or mesh]')
    run(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)


if __name__ == "__main__":
    main()