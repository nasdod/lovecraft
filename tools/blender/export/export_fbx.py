"""Export a checked Blender scene to Unreal: one FBX per mesh plus manifest.json.

Run headless on a saved .blend:
  & "C:\\Program Files\\Blender Foundation\\Blender 5.3\\blender.exe" --background D:\\lovecraft\\tbitc\\blender\\location\\blockout.blend --python D:\\lovecraft\\tools\\blender\\export\\export_fbx.py

Output folder: <story>\\export\\<blend name>\\ (for blockout.blend in
tbitc\\blender\\location that is tbitc\\export\\blockout\\). Options after `--`:
  --out D:\\some\\folder   write somewhere else
  --only Arena             export one collection, or one mesh by name
With --only, manifest.json keeps the other meshes from earlier exports and
replaces just the ones exported now. Usually you run this through
tools\\pipeline\\manage.py rather than by hand.

It runs prepare.py's checks first and exports nothing if any fail.
One FBX per mesh: every mesh keeps its origin at the world origin, so in
Unreal each becomes its own Static Mesh and all of them placed at (0, 0, 0)
rebuild the scene. Materials are NOT exported (Unreal owns them); only the
slot names travel, in the FBX and in the manifest.
"""
import argparse
import math
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))  # so Blender finds prepare.py
from prepare import run_checks  # noqa: E402

MANIFEST_VERSION = 1


def parse_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(prog="export_fbx.py")
    parser.add_argument("--out", help="output folder (default: <story>/export/<blend name>)")
    parser.add_argument("--only", help="a collection name or a mesh name")
    return parser.parse_args(argv)


def default_out_dir(blend):
    """<story>/blender/<area>/<name>.blend -> <story>/export/<name>"""
    return blend.parents[2] / "export" / blend.stem


def export_one(obj, path):
    """Write one mesh to FBX with settings Unreal's importer expects."""
    bpy.ops.object.select_all(action="DESELECT")
    obj.hide_set(False)                          # in memory only; the .blend is never saved
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.export_scene.fbx(
        filepath=str(path),
        use_selection=True,
        object_types={"MESH"},
        apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS",  # metres in Blender -> centimetres in Unreal
        axis_forward="-Z",
        axis_up="Y",
        use_mesh_modifiers=True,
        mesh_smooth_type="FACE",                 # smoothing info Unreal can read; blockout stays faceted
        use_triangles=True,                      # Blender splits concave floors more reliably than Unreal
        use_tspace=False,
        add_leaf_bones=False,
        bake_anim=False,
        use_custom_props=False,
        path_mode="STRIP",                       # no texture paths: materials live in Unreal
        embed_textures=False,
    )


def world_bounds(obj):
    """Min and max corner of the mesh in world space, metres."""
    pts = [obj.matrix_world @ v.co for v in obj.data.vertices]
    return ([round(min(p[i] for p in pts), 4) for i in range(3)],
            [round(max(p[i] for p in pts), 4) for i in range(3)])


def mesh_entry(obj, file_name):
    lo, hi = world_bounds(obj)
    return {
        "name": obj.name,
        "file": file_name,
        "collection": obj.users_collection[0].name if obj.users_collection else "",
        "slots": [s.material.name for s in obj.material_slots],
        "faces": len(obj.data.polygons),
        "min_m": lo,                             # import_assets.py compares these after import
        "max_m": hi,                             # to catch the classic 100x scale mistake
    }


def camera_entries():
    """Blockout cameras, in Blender units and axes; import_assets.py converts them."""
    out = []
    for obj in sorted(bpy.context.scene.objects, key=lambda o: o.name):
        if obj.type != "CAMERA":
            continue
        out.append({
            "name": obj.name,
            "location_m": [round(v, 4) for v in obj.location],
            "rotation_deg": [round(math.degrees(v), 3) for v in obj.rotation_euler],
            "lens_mm": obj.data.lens,
            "sensor_mm": obj.data.sensor_width,
        })
    return out


def main():
    args = parse_args()
    blend = Path(bpy.data.filepath)
    if not bpy.data.filepath:
        sys.exit("export_fbx: open a saved .blend first")

    objs, errors, warnings = run_checks()
    for w in warnings:
        print(f"WARNING  {w}")
    if errors:
        for e in errors:
            print(f"ERROR    {e}")
        sys.exit(f"export_fbx: {len(errors)} error(s), nothing exported. Run prepare.py for the full report.")

    if args.only:
        objs = [o for o in objs if o.name == args.only
                or any(c.name == args.only for c in o.users_collection)]
        if not objs:
            sys.exit(f"export_fbx: no mesh or collection named {args.only}")

    out = Path(args.out) if args.out else default_out_dir(blend)
    out.mkdir(parents=True, exist_ok=True)

    meshes = []
    for obj in objs:
        file_name = f"{obj.name}.fbx"
        export_one(obj, out / file_name)
        meshes.append(mesh_entry(obj, file_name))

    manifest_path = out / "manifest.json"
    if args.only and manifest_path.is_file():
        # Partial export: keep earlier entries, replace the ones exported now.
        fresh = {m["name"] for m in meshes}
        in_scene = {o.name for o in run_checks()[0]}
        kept = [m for m in json.loads(manifest_path.read_text(encoding="utf-8")).get("meshes", [])
                if m["name"] not in fresh and m["name"] in in_scene]
        meshes = sorted(kept + meshes, key=lambda m: m["name"])
    manifest = {
        "version": MANIFEST_VERSION,
        "source": blend.name,
        "area": blend.parent.name,
        "exported_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "units": "m",
        "meshes": meshes,
        "cameras": camera_entries(),
    }
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"\n=== export_fbx: {len(objs)} meshes exported ({len(meshes)} in manifest), "
          f"{len(manifest['cameras'])} cameras -> {out}\n")

if __name__ == "__main__":
    main()