"""Build M_PropWorn: old metal with grime in patches and dust on top.

Run inside the Unreal editor:
  py "D:/lovecraft/tools/unreal/materials/generate/make_worn_material.py"

  Color, GrimeColor, DustColor   the metal, the dark dirt, the pale cave dust
  Grime, Dust                    how much of each, 0 = clean, 1 = covered
  PatchSize                      size of a dirty patch in cm
  FootZ, FootHeight              dust kicked up from the floor: height of the prop's
                                 bottom, measured from its origin, and how far up it goes
  Streaks                        0 = the grime is only patches, 1 = only streaks running down
  Roughness, Metallic            of the clean metal; dirt is always dull

The dirt is calculated, there is no texture. It is tied to the prop itself, so
it stays in place when the lantern swings. The values in use are in
../use_prop_materials.py.
"""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
from material_graph import empty_material, finish, link, node, number, output  # noqa: E402

NAME = "M_PropWorn"
PROP = unreal.MaterialProperty
COLORS = {"Color": (0.070, 0.038, 0.018), "GrimeColor": (0.012, 0.009, 0.007), "DustColor": (0.13, 0.095, 0.060)}
NUMBERS = {"Grime": 0.5, "Dust": 0.5, "PatchSize": 3.5, "FootZ": -1000.0, "FootHeight": 6.0,    # -1000 = no foot dust
           "Streaks": 0.35}
GRIME_ROUGHNESS, DUST_ROUGHNESS = 0.75, 0.95

# P = place on the prop in cm, N = where the surface faces. Gives x = grime, y = dust, both 0 to 1.
# Two sums of soft noise: round patches, and streaks that run down the sides.
CODE = """
float sums[2];
for (int kind = 0; kind < 2; kind++)
{
    float3 q = kind == 0 ? P / PatchSize : P * float3(1.6, 1.6, 0.25) + 9.0;
    float size = 0.5;
    float total = 0.0;
    float most = 0.0;
    for (int octave = 0; octave < (kind == 0 ? 4 : 2); octave++)
    {
        float3 cell = floor(q);
        float3 f = q - cell;
        f = f * f * (3.0 - 2.0 * f);
        float value = 0.0;
        for (int c = 0; c < 8; c++)
        {
            float3 k = float3(c & 1, (c >> 1) & 1, (c >> 2) & 1);
            float h = frac(sin(dot(cell + k, float3(127.1, 311.7, 74.7))) * 43758.5453);
            float3 w = lerp(1.0 - f, f, k);
            value += h * w.x * w.y * w.z;
        }
        total += value * size;
        most += size;
        size *= 0.5;
        q = q * 2.03 + 17.1;
    }
    sums[kind] = total / most;
}
float mixed = saturate((lerp(sums[0], sums[1], Streaks) - 0.25) * 2.0);
float grime = smoothstep(0.78 - Grime, 1.22 - Grime, mixed);
float foot = 1.0 - smoothstep(FootZ, FootZ + FootHeight, P.z + (sums[0] - 0.5) * 5.0);
float top = smoothstep(0.25, 0.95, N.z) * (0.35 + 0.65 * sums[0]);
return float3(grime, saturate(Dust * max(top, foot)), 0.0);
"""


def pin(name):
    made = unreal.CustomInput()
    made.set_editor_property("input_name", name)
    return made


def place_on_prop(mat):
    """The position measured from the prop's own origin, so the dirt moves and turns with it."""
    space = unreal.MaterialPositionTransformSource
    local = node(mat, unreal.MaterialExpressionTransformPosition, -900, -400,
                 transform_source_type=space.TRANSFORMPOSSOURCE_WORLD, transform_type=space.TRANSFORMPOSSOURCE_LOCAL)
    link(node(mat, unreal.MaterialExpressionWorldPosition, -1100, -400), local)
    return local


def dirt(mat):
    """The two masks, grime and dust."""
    masks = node(mat, unreal.MaterialExpressionCustom, -400, -400, code=CODE.strip(), description="Grime and dust",
                 output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT3,
                 inputs=[pin(name) for name in ("P", "N", *NUMBERS)])
    link(place_on_prop(mat), masks, "P")
    link(node(mat, unreal.MaterialExpressionVertexNormalWS, -900, -300), masks, "N")
    for row, (name, value) in enumerate(NUMBERS.items()):
        link(number(mat, name, value, row * 100 - 200), masks, name)
    channels = []
    for red in (True, False):
        channel = node(mat, unreal.MaterialExpressionComponentMask, -200, -400 if red else -300,
                       r=red, g=not red, b=False, a=False)
        link(masks, channel)
        channels.append(channel)
    return channels


def covered(mat, clean, under_grime, under_dust, masks, y):
    """clean -> grime -> dust, blended by the two masks."""
    for step, (value, mask) in enumerate(zip((under_grime, under_dust), masks)):
        blend = node(mat, unreal.MaterialExpressionLinearInterpolate, step * 200, y)
        link(clean, blend, "A")
        link(value, blend, "B")
        link(mask, blend, "Alpha")
        clean = blend
    return clean


def constant(mat, value, y):
    return node(mat, unreal.MaterialExpressionConstant, -200, y, r=value)


def main():
    mat = empty_material(NAME)
    masks = dirt(mat)
    colors = [node(mat, unreal.MaterialExpressionVectorParameter, -400, 400 + row * 200, parameter_name=name,
                   default_value=unreal.LinearColor(*rgb, 1.0)) for row, (name, rgb) in enumerate(COLORS.items())]
    output(covered(mat, *colors, masks, 0), PROP.MP_BASE_COLOR)
    output(covered(mat, number(mat, "Roughness", 0.42, 400), constant(mat, GRIME_ROUGHNESS, 200),
                   constant(mat, DUST_ROUGHNESS, 280), masks, 200), PROP.MP_ROUGHNESS)
    output(covered(mat, number(mat, "Metallic", 0.85, 500), constant(mat, 0.1, 400),
                   constant(mat, 0.0, 480), masks, 400), PROP.MP_METALLIC)
    finish(mat, NAME)


main()