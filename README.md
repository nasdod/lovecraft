# Lovecraft visual novels

Cinematic visual novels based on H. P. Lovecraft's stories, one story per release, in the order he wrote them. This is a hobby project.

**In progress: *The Beast in the Cave* (1905)**, in real-time 3D with Unreal Engine 5.9. The player reads Lovecraft's original text and clicks, while the scene plays in first person: a lost tourist, a dying lantern, and something walking in the dark.

| Path hall | Arena, lantern lit | Arena, lantern out |
|---|---|---|
| ![Path hall](docs/images/path_hall.jpg) | ![Arena by lantern light](docs/images/arena_lantern.jpg) | ![Arena in the dark](docs/images/arena_dark.jpg) |

Screenshots from the Unreal editor with test lighting.

## The idea: the cave is code

There are no downloaded models. Python scripts build every wall, tunnel and stone in Blender, and the pipeline brings them into Unreal:

```
Python scripts -> Blender -> checks -> FBX files + manifest.json -> Unreal level -> size check
```

To change the cave, I change a number in a script and run two commands in Unreal's console:

```
py "D:/lovecraft/tools/pipeline/manage.py" build blockout
py "D:/lovecraft/tools/pipeline/manage.py" sync blockout
```

The scripts were developed with the help of AI, see [CREDITS.md](CREDITS.md). The textures are free CC0 photos from Poly Haven.

## Engineering decisions

**One entry point.** Blender and Unreal each have their own Python, console and long commands. `manage.py`, inspired by Django, hides that behind six words: `build`, `check`, `export`, `import`, `cameras`, `sync`. It only coordinates; the work stays in small separate scripts.

**Models are checked on the way from Blender to Unreal.** The two programs use different units and axes, so models can arrive 100 times too big, or mirrored. The pipeline guards against it at each step:
1. Before export, `prepare.py` checks names, scale, rotation and materials. One error stops the export.
2. `export_fbx.py` uses one fixed set of export settings and writes the size of every mesh to `manifest.json`.
3. After import, `import_assets.py` compares each mesh in Unreal with the manifest and reports any difference.
4. `place_cameras.py` works out which way the Y axis was flipped, and places the cameras to match.

**Same input, same cave.** All random shapes use fixed seeds, so a rebuild gives the same result. The FBX files are generated, so they stay out of git.

**One file, one job.** Each place in the cave has its own file. Shared rock shapes are in another, and the entry point only puts them together. Blender owns the shapes, Unreal owns materials and light.

**Isolated Python tools.** Standalone tools run in a virtual environment, and `pyproject.toml` records the Python version and packages. Blender and Unreal keep their own Python, so the pipeline scripts need nothing extra installed.

**Ready for more stories.** `manage.py` works for any story. Each one is a folder with its own small `pipeline.toml`, and its scenes are found automatically.

**A shader problem solved with data.** The rock texture is projected from three sides, which left hard seams on low poly rock, like pasted paper. Now `texture_blend.py` stores the average direction of the nearby rock in each mesh, and the shader uses it to blend softly.

## Structure

```
tools/                     shared by all stories
  pipeline/                manage.py and its guide
  blender/export/          checks, FBX and manifest export
  unreal/importers/        meshes, textures, cameras
  unreal/materials/        rock and ground materials
  unreal/look_tests/       test lighting: lantern, darkness, tourists
tbitc/                     The Beast in the Cave
  pipeline.toml            settings for this story
  blender/location/        scripts that build the cave
  textures/                source textures
  BeastInTheCave/          Unreal project
```

## Status

| Part | State |
|---|---|
| Blender to Unreal pipeline | working |
| Cave: path hall, dark passage, arena | shape, rock and basic light done |
| Lantern, water, throwable stones | next |
| Hero, guide, tourists, creature | planned |
| Text, voice, sound, saves (C++) | planned |

There is nothing to play yet.

## Run it

Setup and all commands: [tools/pipeline/pipeline.md](tools/pipeline/pipeline.md).

## License

- **Code:** MIT, see [LICENSE](LICENSE). This covers the Python scripts, including the shader code inside them.
- **Everything else** (3D models, the level, materials, pictures and the game itself): all rights reserved.
- **Third-party material** keeps its own license: the textures are CC0, see [CREDITS.md](CREDITS.md). Files with an Epic Games notice are under the Unreal Engine license.