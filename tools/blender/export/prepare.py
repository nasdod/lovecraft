"""Check a Blender scene before export to Unreal. Reads only, changes nothing.

Run headless on a saved .blend:
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background D:\\lovecraft\\tbitc\\blender\\location\\blockout.blend --python D:\\lovecraft\\tools\\blender\\export\\prepare.py

Prints a report and exits with code 1 if anything would break the export.
Errors block the export; warnings are worth a look but don't.

What it checks, per mesh that will be exported:
  - name starts with SM_, or SK_ if it hangs on a skeleton (Unreal convention)
  - rotation applied (0, 0, 0) and scale applied (1, 1, 1)
  - has faces
  - has material slots, none empty, all named M_...
Scene-wide: metric units at scale 1.0, and no two meshes that differ only
by letter case (Windows file names would clash).
"""
import sys

import bpy

SKIP_COLLECTIONS = {"ScaleRefs"}   # helpers that never go to Unreal
MESH_PREFIX = "SM_"
SKELETAL_PREFIX = "SK_"
MATERIAL_PREFIX = "M_"
EPS = 1e-6


def export_meshes():
    """Mesh objects that will be exported: everything not in a skipped collection."""
    out = []
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        if any(c.name in SKIP_COLLECTIONS for c in obj.users_collection):
            continue
        out.append(obj)
    return sorted(out, key=lambda o: o.name)


def check_scene(errors, warnings):
    units = bpy.context.scene.unit_settings
    if units.system != "METRIC" or abs(units.scale_length - 1.0) > EPS:
        errors.append(f"scene units: {units.system} at scale {units.scale_length}, need METRIC at 1.0")


def check_object(obj, errors, warnings):
    name = obj.name
    prefix = SKELETAL_PREFIX if obj.find_armature() else MESH_PREFIX
    if not name.startswith(prefix):
        errors.append(f"{name}: name must start with {prefix}")
    if any(abs(r) > EPS for r in obj.rotation_euler):
        errors.append(f"{name}: rotation not applied (Ctrl+A > Rotation)")
    if any(abs(s - 1.0) > EPS for s in obj.scale):
        errors.append(f"{name}: scale not applied (Ctrl+A > Scale)")
    if obj.location.length > EPS:
        warnings.append(f"{name}: origin is not at the world origin ({tuple(round(v, 2) for v in obj.location)})")
    if not obj.data.polygons:
        errors.append(f"{name}: has no faces")
    slots = obj.material_slots
    if not slots:
        errors.append(f"{name}: no material slot")
    for i, slot in enumerate(slots):
        if slot.material is None:
            errors.append(f"{name}: slot {i} is empty")
        elif not slot.material.name.startswith(MATERIAL_PREFIX):
            errors.append(f"{name}: slot {i} '{slot.material.name}' must start with {MATERIAL_PREFIX}")


def check_name_clashes(objs, errors):
    seen = {}
    for obj in objs:
        key = obj.name.lower()
        if key in seen:
            errors.append(f"{obj.name} and {seen[key]} differ only by case")
        seen[key] = obj.name


def run_checks():
    """All checks on the open scene. Returns (meshes to export, errors, warnings).
    export_fbx.py calls this too, so the rules live in one place."""
    errors, warnings = [], []
    objs = export_meshes()
    check_scene(errors, warnings)
    for obj in objs:
        check_object(obj, errors, warnings)
    check_name_clashes(objs, errors)
    return objs, errors, warnings


def main():
    objs, errors, warnings = run_checks()
    faces = sum(len(o.data.polygons) for o in objs)
    slots = sorted({s.material.name for o in objs for s in o.material_slots if s.material})
    print(f"\n=== prepare: {bpy.data.filepath or '(unsaved scene)'}")
    print(f"meshes to export: {len(objs)}, faces: {faces}")
    print(f"material slots: {', '.join(slots) or 'none'}")
    for w in warnings:
        print(f"WARNING  {w}")
    for e in errors:
        print(f"ERROR    {e}")
    print(f"=== {len(errors)} error(s), {len(warnings)} warning(s): "
          f"{'NOT ready' if errors else 'ready'} for export\n")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()