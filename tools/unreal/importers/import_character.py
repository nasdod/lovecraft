"""Import a character's export folder (SK_*.fbx, Pose_*.fbx, manifest.json) into the Unreal project.

Usually run through tools/pipeline/manage.py, which calls run().

  1. Imports every mesh to /Game/Characters/<Name>/. The largest mesh goes
     first and makes the skeleton; the others use the same one.
  2. Gives every slot its material: M_Hero_Jacket gets MI_Hero_Jacket, which
     use_character_materials.py makes.
  3. Imports every pose as an animation for that skeleton.
  4. Compares the sizes with Blender.
A character is not placed in the level, see look_tests/hero_test.py.
"""
import json
from pathlib import Path

import unreal

ROOT = "/Game/Characters"
MATERIALS = "/Game/Materials/Characters"
SIZE_TOLERANCE_CM = 1.0
library = unreal.EditorAssetLibrary


def log(msg):
    unreal.log(f"[import_character] {msg}")


def warn(msg):
    unreal.log_warning(f"[import_character] {msg}")


def pipeline(name, skeleton, only_pose):
    """What Unreal should take from one FBX file."""
    made = unreal.InterchangeGenericAssetsPipeline()
    made.set_editor_property("asset_name", name)
    shared = made.get_editor_property("common_skeletal_meshes_and_animations_properties")
    shared.set_editor_property("skeleton", skeleton)
    shared.set_editor_property("import_only_animations", only_pose)
    common = made.get_editor_property("common_meshes_properties")
    common.set_editor_property("recompute_normals", False)          # keep Blender's smooth and hard edges
    mesh = made.get_editor_property("mesh_pipeline")
    mesh.set_editor_property("import_static_meshes", False)
    mesh.set_editor_property("import_skeletal_meshes", not only_pose)
    mesh.set_editor_property("create_physics_asset", False)         # nothing pushes him around
    made.get_editor_property("animation_pipeline").set_editor_property("import_animations", only_pose)
    material = made.get_editor_property("material_pipeline")
    material.set_editor_property("import_materials", False)         # Unreal owns the materials
    material.get_editor_property("texture_pipeline").set_editor_property("import_textures", False)
    return made


def import_file(path, name, folder, kind, skeleton=None):
    """Import one FBX. Returns the new asset of the given class, or None."""
    options = unreal.InterchangePipelineStackOverride()
    options.add_pipeline(pipeline(name, skeleton, kind is unreal.AnimSequence))
    task = unreal.AssetImportTask()
    for key, value in {"filename": str(path), "destination_path": folder, "automated": True,
                       "replace_existing": True, "save": True, "options": options}.items():
        task.set_editor_property(key, value)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    found = [unreal.load_asset(p) for p in task.get_editor_property("imported_object_paths")]
    asset = next((a for a in found if isinstance(a, kind)), None)
    if asset is None:
        warn(f"{name}: no {kind.__name__} came out of {path.name}, only {[a.get_name() for a in found if a]}")
    elif asset.get_name() != name:
        warn(f"{name}: imported under another name, {asset.get_path_name()}")
    return asset


def assign_materials(mesh, slots):
    """Returns how many slots stayed without a material."""
    materials = list(mesh.get_editor_property("materials"))
    names = [str(m.get_editor_property("material_slot_name")) for m in materials]
    missing = 0
    for place, slot in enumerate(slots):
        path = f"{MATERIALS}/MI_{slot.removeprefix('M_')}"
        index = names.index(slot) if slot in names else place if len(names) == len(slots) else -1
        if index < 0 or not library.does_asset_exist(path):
            warn(f"{mesh.get_name()}, {slot}: " + ("slot not found on the mesh" if index < 0 else
                 f"{path} not found, run use_character_materials.py"))
            missing += 1
            continue
        materials[index].set_editor_property("material_interface", unreal.load_asset(path))
    mesh.set_editor_property("materials", materials)
    library.save_loaded_asset(mesh)
    return missing


def right_size(mesh, entry):
    half = mesh.get_imported_bounds().get_editor_property("box_extent")
    got = [2 * half.x, 2 * half.y, 2 * half.z]
    want = [(hi - lo) * 100.0 for lo, hi in zip(entry["min_m"], entry["max_m"])]
    if all(abs(g - w) <= SIZE_TOLERANCE_CM for g, w in zip(got, want)):
        return True
    warn(f"{entry['name']}: size is {[round(g) for g in got]} cm, expected {[round(w) for w in want]}")
    return False


def run(folder):
    folder = Path(folder)
    manifest = json.loads((folder / "manifest.json").read_text(encoding="utf-8"))
    target = f"{ROOT}/{folder.name.capitalize()}"
    entries = sorted(manifest["meshes"], key=lambda entry: -entry["faces"])
    first = unreal.load_asset(f"{target}/{entries[0]['name']}") \
        if library.does_asset_exist(f"{target}/{entries[0]['name']}") else None
    skeleton = first.get_editor_property("skeleton") if first else None
    problems = 0
    for entry in entries:
        mesh = import_file(folder / entry["file"], entry["name"], target, unreal.SkeletalMesh, skeleton)
        if mesh is None:
            problems += 1
            continue
        skeleton = skeleton or mesh.get_editor_property("skeleton")
        problems += assign_materials(mesh, entry["slots"]) + (not right_size(mesh, entry))
    if skeleton is None:
        warn("no skeleton, so the poses are left out")
        return False
    for pose in manifest["poses"]:
        problems += import_file(folder / pose["file"], pose["name"], target, unreal.AnimSequence, skeleton) is None
    log(f"done: {len(entries)} meshes, {len(manifest['poses'])} poses, {problems} problem(s)")
    return problems == 0