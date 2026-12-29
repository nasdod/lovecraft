"""One entry point for the Blender -> Unreal pipeline, in the spirit of Django's manage.py.

Inside Unreal (Output Log, Cmd box set to "Cmd"):
  py "D:/lovecraft/tools/pipeline/manage.py" sync blockout
  py "D:/lovecraft/tools/pipeline/manage.py" sync blockout Arena
  py "D:/lovecraft/tools/pipeline/manage.py" sync blockout SM_BO_Arena_CentralWall

Commands (scene = a name from the story's pipeline.toml, e.g. blockout):
  build  <scene>            Blender: rebuild the .blend from its script
  check  <scene>            Blender: run prepare.py's checks
  export <scene> [target]   Blender: write FBX files + manifest.json
  import <scene> [target]   Unreal: import from the export folder (inside Unreal only)
  cameras <scene>           Unreal: place the Blender cameras (inside Unreal only)
  sync   <scene> [target]   export, import, then cameras (inside Unreal only)
target = a collection name (Path, Passage, Arena) or one mesh name; leave it
out for the whole scene. A partial sync replaces only those meshes and actors.

build, check and export also work from a terminal (venv active), from any folder:
  python D:\\lovecraft\\tools\\pipeline\\manage.py --story tbitc export blockout

The story: --story <name> means D:\\lovecraft\\<name>. Without it, the nearest
folder holding pipeline.toml above the open Unreal project (or the current folder).
Scenes are found by themselves: every .blend under <story>\\blender is a scene
named after its file (blockout.blend -> blockout). pipeline.toml [scenes] is
only for overrides (another name, or two files with the same name).
This file only orchestrates; the real work stays in prepare.py,
export_fbx.py and import_assets.py.
"""
import argparse
import subprocess
import sys
import tomllib
from pathlib import Path

try:
    import unreal                           # present only inside the Unreal editor
except ImportError:
    unreal = None

TOOLS = Path(__file__).resolve().parents[1]                 # D:/lovecraft/tools
SERIES = TOOLS.parent                                       # D:/lovecraft
PREPARE = TOOLS / "blender" / "export" / "prepare.py"
EXPORT = TOOLS / "blender" / "export" / "export_fbx.py"
EXPORT_CHARACTER = TOOLS / "blender" / "export" / "export_character.py"
IMPORT_DIR = TOOLS / "unreal" / "importers"                 # import_assets.py, place_cameras.py
CONFIG_NAME = "pipeline.toml"


def say(msg):
    if unreal:
        unreal.log(f"[manage] {msg}")
    else:
        print(f"[manage] {msg}")


def fail(msg):
    if unreal:
        unreal.log_error(f"[manage] {msg}")
    raise SystemExit(f"[manage] {msg}")


def find_story(name=None):
    """--story name under D:/lovecraft, else the nearest folder with pipeline.toml."""
    if name:
        story = SERIES / name
        if not (story / CONFIG_NAME).is_file():
            fail(f"{story} has no {CONFIG_NAME}")
        return story
    if unreal:
        start = Path(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()))
    else:
        start = Path.cwd()
    for folder in [start, *start.parents]:
        if (folder / CONFIG_NAME).is_file():
            return folder
    fail(f"no {CONFIG_NAME} found in {start} or any folder above it; add --story <name>")

def check_project(story, command):
    """Commands that change the open Unreal project must match that project's story."""
    if unreal and command in ("import", "cameras", "sync") and find_story() != story:
        fail(f"--story {story.name} does not match the open Unreal project ({find_story().name})")

def load_config(story):
    with open(story / CONFIG_NAME, "rb") as f:
        return tomllib.load(f)


def find_scenes(story, config):
    """Every .blend under <story>/blender, by file name; [scenes] in the toml wins."""
    found = {}
    for blend in sorted((story / "blender").rglob("*.blend")):
        if blend.stem in found:
            fail(f"two scenes named '{blend.stem}': {found[blend.stem]} and {blend}; "
                 f"name one in [scenes] of {CONFIG_NAME}")
        found[blend.stem] = blend
    for name, rel in config.get("scenes", {}).items():
        found[name] = story / rel
    return found


def scene_paths(story, config, scene):
    scenes = find_scenes(story, config)
    if scene not in scenes:
        fail(f"unknown scene '{scene}'; {CONFIG_NAME} has: {', '.join(scenes) or 'none'}")
    blend = scenes[scene]
    if not blend.is_file():
        fail(f"{blend} does not exist")
    return blend, story / "export" / scene

def build_script(story, scene):
    """The script that builds a scene: <scene>.py or patch_<scene>.py under <story>/blender."""
    names = (f"{scene}.py", f"patch_{scene}.py")
    found = [p for p in sorted((story / "blender").rglob("*.py")) if p.name in names]
    if len(found) != 1:
        fail(f"expected one of {' / '.join(names)} under {story / 'blender'}, "
             f"found: {', '.join(map(str, found)) or 'none'}")
    return found[0]

def run_blender(config, blend, script, extra=()):
    """Run a script in headless Blender; print its output; stop on failure."""
    exe = config.get("blender", {}).get("exe")
    if not exe or not Path(exe).is_file():
        fail(f"set [blender] exe in {CONFIG_NAME} to blender.exe")
    start = str(blend) if blend else "--factory-startup"
    cmd = [exe, "--background", start, "--python-exit-code", "1",
           "--python", str(script), "--", *extra]
    say(f"Blender: {script.name} {' '.join(extra)}")
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    shown = set()
    for line in result.stdout.splitlines():
        if line.startswith(("===", "ERROR", "WARNING", "meshes", "material", "export_fbx", "Saved")):
            say(line)
            shown.add(line)
    if result.returncode != 0:
        for line in (result.stdout + result.stderr).splitlines()[-15:]:
            if line not in shown:
                say(line)
        fail(f"{script.name} failed (exit code {result.returncode})")

def cmd_build(story, config, args):
    run_blender(config, None, build_script(story, args.scene))

def cmd_check(story, config, args):
    blend, _ = scene_paths(story, config, args.scene)
    run_blender(config, blend, PREPARE)

def is_character(blend, args):
    """Scenes in a "characters" folder have a skeleton: they need their own export and import."""
    if blend.parent.name != "characters":
        return False
    if args.target:
        fail("a character always goes as a whole: leave out the target")
    return True

def cmd_export(story, config, args):
    blend, out = scene_paths(story, config, args.scene)
    if is_character(blend, args):
        run_blender(config, blend, EXPORT_CHARACTER, ["--out", str(out)])
        return
    extra = ["--out", str(out)] + (["--only", args.target] if args.target else [])
    run_blender(config, blend, EXPORT, extra)

def unreal_script(name):
    """Load a script from tools/unreal/importers fresh, so edits apply without restarting Unreal."""
    if not unreal:
        fail(f"{name} runs inside the Unreal editor only")
    if str(IMPORT_DIR) not in sys.path:
        sys.path.insert(0, str(IMPORT_DIR))
    import importlib
    return importlib.reload(importlib.import_module(name))


def cmd_import(story, config, args):
    blend, out = scene_paths(story, config, args.scene)
    if is_character(blend, args):
        good = unreal_script("import_character").run(out)
    else:
        good = unreal_script("import_assets").run(out, args.target)
    if not good:
        fail("import finished with problems; see the lines above")


def cmd_cameras(story, config, args):
    _, out = scene_paths(story, config, args.scene)
    unreal_script("place_cameras").run(out)


def cmd_sync(story, config, args):
    if not unreal:
        fail("sync runs inside the Unreal editor only (it ends with the import)")
    cmd_export(story, config, args)
    cmd_import(story, config, args)
    cmd_cameras(story, config, args)


COMMANDS = {"build": cmd_build, "check": cmd_check, "export": cmd_export, "import": cmd_import,
            "cameras": cmd_cameras, "sync": cmd_sync}

def main():
    parser = argparse.ArgumentParser(prog="manage.py", description="Blender -> Unreal pipeline")
    parser.add_argument("--story", help="story folder name under D:/lovecraft, e.g. tbitc")
    parser.add_argument("command", choices=COMMANDS)
    parser.add_argument("scene", help="scene name from pipeline.toml, e.g. blockout")
    parser.add_argument("target", nargs="?", help="collection or mesh name (optional)")
    args = parser.parse_args(sys.argv[1:])
    story = find_story(args.story)
    check_project(story, args.command)
    say(f"story: {story.name}")
    config = load_config(story)
    COMMANDS[args.command](story, config, args)
    say(f"{args.command} {args.scene} {args.target or ''}: done")


if __name__ == "__main__":
    main()