# Set up and run

Paths below assume the repository is in `D:\lovecraft`. Another folder works too: change the paths in the commands.

## What you need
- Windows, Unreal Engine 5.9, Blender 5.3
- Visual Studio 2026 with the C++ game workload (the Unreal project has a C++ module)
- Python 3.12 or newer, only for running `manage.py` from a terminal
- Git with Git LFS

## First time
1. Clone:
   ```
   git lfs install
   git clone git@github.com:nasdod/lovecraft.git D:\lovecraft
   ```
2. Check the path to `blender.exe` in `tbitc\pipeline.toml`.
3. Right-click `tbitc\BeastInTheCave\BeastInTheCave.uproject` > Generate Visual Studio project files, then open the project. Unreal offers to build the missing module: agree. The first start is slow, because Unreal rebuilds its caches.
4. In Unreal, open Project Settings > Plugins > Python and add `D:/lovecraft/tools/unreal/startup/limit_fps.py` to Startup Scripts. It caps the editor at 30 FPS. Do this once for each new story.

The meshes, materials and the level are in the repository, so the cave is there without running the pipeline.

## Where commands run
- **Terminal:** `build`, `check`, `export`. Add `--story tbitc`.
- **Unreal, Output Log, box set to "Cmd":** everything. Put `py` in front.

## Change the cave
The cave's scene is called `blockout`. In Unreal:
```
py "D:/lovecraft/tools/pipeline/manage.py" build blockout
py "D:/lovecraft/tools/pipeline/manage.py" sync blockout
```
Then save with Ctrl+S.

`build` runs the scripts in `tbitc/blender/location` and writes `blockout.blend`. `sync` exports, imports and places the cameras.

If `blockout.blend` is open in Blender, use File > Revert after a build. Don't save the old window, or it overwrites the new cave.

| Command | What it does | Where |
|---|---|---|
| `build <scene>` | rebuilds the .blend from its script | both |
| `check <scene>` | looks for mistakes before export | both |
| `export <scene> [target]` | writes FBX files and `manifest.json` | both |
| `import <scene> [target]` | brings them into the open level | Unreal |
| `cameras <scene>` | places the test cameras | Unreal |
| `sync <scene> [target]` | export + import + cameras | Unreal |

`target` is a collection (`Path`, `Passage`, `Arena`) or one mesh name. A smaller target is faster and heats the computer less.

## Materials
Only needed for a new texture set or changed material settings:
```
py "D:/lovecraft/tools/unreal/importers/import_textures.py" "D:/lovecraft/tbitc/textures/cliff_side"
py "D:/lovecraft/tools/unreal/materials/generate/make_rock_material.py" cliff_side
py "D:/lovecraft/tools/unreal/materials/use_rock_material.py" on
py "D:/lovecraft/tools/unreal/materials/use_ground_material.py" on
```
Tuned values live in the `use_*` scripts. Running them with `on` resets the materials to those values.

## Test lighting
Run in this order, because `sync` and `cameras` replace the cameras that the lights hang on:
```
py "D:/lovecraft/tools/pipeline/manage.py" cameras blockout
py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on CAM_07_HeroSpot
py "D:/lovecraft/tools/unreal/look_tests/dark_test.py" on CAM_07_HeroSpot
```
- Each script also takes `off`.
- Always name the camera. Without a name, `lantern_test.py` uses `CAM_02_Path`, and the arena stays black.
- `lantern_test.py on` deletes the previous test lantern and any copies of it.
- `group_test.py on` puts the tourists on the path, as cylinders with lamps.
- To look through a camera: right-click it in the Outliner > Pilot. G hides the icons.

Cameras: `CAM_02_Path`, `CAM_03_Chasm`, `CAM_12a_PassageDown`, `CAM_12b_Fork`, `CAM_13b_Exit`, `CAM_07_HeroSpot`, `CAM_01_ArenaWide`, `CAM_20_ArenaWide`. The numbers are story scenes.

## Units
Blender uses metres, Unreal centimetres, and Unreal's Y points the other way. The import scripts handle both. World zero is the floor point where the dark passage leaves the path hall.

## Props
A scene in `<story>/blender/props` is a prop. It goes to `/Game/Props`, and is not placed in the level.

The first time, or after changing the numbers in `use_prop_materials.py`:
```
py "D:/lovecraft/tools/unreal/materials/generate/make_prop_materials.py"
py "D:/lovecraft/tools/unreal/materials/generate/make_lantern_shadow.py"
py "D:/lovecraft/tools/unreal/materials/generate/make_worn_material.py"
py "D:/lovecraft/tools/unreal/materials/use_prop_materials.py"
```
After changing the model:
```
py "D:/lovecraft/tools/pipeline/manage.py" build hero_lantern
py "D:/lovecraft/tools/pipeline/manage.py" sync hero_lantern
```
The guide's lantern is the prop `guide_lantern`. To see it in the dark cave:
```
py "D:/lovecraft/tools/unreal/look_tests/beam_test.py" look CAM_07_HeroSpot
py "D:/lovecraft/tools/unreal/look_tests/beam_test.py" hand CAM_07_HeroSpot
```
## Characters
A scene in `<story>/blender/characters` is a character: a skeleton, `SK_` meshes and poses. It goes to `/Game/Characters`, and is not placed in the level.

The materials come first, also after changing the numbers in `use_character_materials.py`:
```
py "D:/lovecraft/tools/unreal/materials/generate/make_prop_materials.py"
py "D:/lovecraft/tools/unreal/materials/use_character_materials.py"
```
Then the model:
```
py "D:/lovecraft/tools/pipeline/manage.py" sync hero
```
To look at him on the path, with the lantern in his hand:
```
py "D:/lovecraft/tools/unreal/look_tests/hero_test.py" on
py "D:/lovecraft/tools/unreal/look_tests/lantern_test.py" on SK_Hero_Body
```
To look through his eyes instead, with the lantern in his hand:
```
py "D:/lovecraft/tools/unreal/look_tests/eyes_test.py" on CAM_07_HeroSpot
```