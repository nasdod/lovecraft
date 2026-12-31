"""Draws the cloth, leather and hair textures: nothing to download, nobody else's rights.

Run inside Unreal, Output Log, Cmd box set to "Cmd" (or with any Python; Unreal stands still for about half a minute):
  py "D:/lovecraft/tools/textures/make_cloth_textures.py" "D:/lovecraft/tbitc/textures"

Every pattern of cloth_patterns.py becomes a folder with three pictures, named
like the ones from Poly Haven, so import_textures.py takes them as they are:
  *_diff_*     light and dark threads; the colour itself comes from the Material Instance
  *_nor_dx_*   relief
  *_arm_*      shadow between the threads, roughness, metal (none)
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the files beside this one
import png_file  # noqa: E402
from cloth_patterns import PATTERNS  # noqa: E402

SIZE = 512


def draw(folder, name):
    pattern, relief, dull = PATTERNS[name]
    spots = [pattern(column / SIZE, row / SIZE) for row in range(SIZE) for column in range(SIZE)]
    height = [h for h, _ in spots]
    normal = []
    for row in range(SIZE):
        here, above, below = row * SIZE, (row - 1) % SIZE * SIZE, (row + 1) % SIZE * SIZE
        for column in range(SIZE):
            x = (height[here + column - 1 if column else here + SIZE - 1] - height[here + (column + 1) % SIZE]) * relief / 2
            y = (height[above + column] - height[below + column]) * relief / 2
            size = (x * x + y * y + 1) ** 0.5
            normal.append((0.5 + 0.5 * x / size, 0.5 + 0.5 * y / size, 0.5 + 0.5 / size))
    folder.mkdir(parents=True, exist_ok=True)
    png_file.write(folder / f"{name}_diff_512.png", SIZE, [(b, b, b) for _, b in spots])
    png_file.write(folder / f"{name}_nor_dx_512.png", SIZE, normal)
    png_file.write(folder / f"{name}_arm_512.png", SIZE,
                   [(min(1.0, 0.35 + 0.9 * h), dull + 0.15 * (0.5 - h), 0.0) for h in height])


def main():
    if len(sys.argv) < 2:
        raise SystemExit('[make_cloth_textures] usage: py "make_cloth_textures.py" "<textures folder>"')
    for name in PATTERNS:
        draw(Path(sys.argv[1]) / name, name)
        print(f"[make_cloth_textures] {name}")


main()