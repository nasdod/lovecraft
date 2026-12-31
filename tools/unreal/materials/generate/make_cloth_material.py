"""Build M_Cloth: woven cloth, leather and hair on people, from one small repeating texture set.

Run inside the Unreal editor, after import_textures.py:
  py "D:/lovecraft/tools/unreal/materials/generate/make_cloth_material.py"

  Color                      the colour of the cloth; the texture only makes it lighter and darker
  ColorMap, NormalMap, ARMMap   the texture set, see ../../../textures/make_cloth_textures.py
  TileSize                   cm of cloth covered by one repeat of the texture
  Threads                    how much lighter and darker single threads are, 0 = one colour
  Wear                       large faded and dirty places, 0 = new
  NormalStrength             relief, 1 = as drawn
  Fuzz                       loose fibres that catch the light at the edge of a sleeve, 0 = none
  Roughness                  average; the texture varies around it

This script owns M_Cloth. The values in use are in ../use_character_materials.py.
"""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
from material_graph import empty_material, finish, link, node, number, output  # noqa: E402

NAME = "M_Cloth"
DEFAULT_SET = "/Game/Textures/cloth_twill/T_cloth_twill_"
PROP = unreal.MaterialProperty
OUT = unreal.CustomMaterialOutputType.CMOT_FLOAT3
SAMPLER = unreal.MaterialSamplerType
MAPS = {"ColorMap": ("Diff", SAMPLER.SAMPLERTYPE_COLOR), "NormalMap": ("Normal", SAMPLER.SAMPLERTYPE_NORMAL),
        "ARMMap": ("ARM", SAMPLER.SAMPLERTYPE_MASKS)}
NUMBERS = {"TileSize": 5.0, "Threads": 1.0, "Wear": 0.3, "NormalStrength": 1.0, "Fuzz": 0.3, "Roughness": 0.9}

PLACE = "float2 at = UV * 10.0 / TileSize;\n"               # the models' UVs: 1 = 10 cm

# Dividing by the smallest mip (= the average) keeps the colour where Color puts it.
# Wear is the same texture read 9 and 23 times larger and blurred, so there is no second one to load.
COLOUR = PLACE + """
float mean = max(Texture2DSampleLevel(Tex, TexSampler, float2(0.5, 0.5), 16.0).g, 0.02);
float thread = Texture2DSample(Tex, TexSampler, at).g / mean;
float spots = Texture2DSampleLevel(Tex, TexSampler, at / 9.0 + 0.31, 5.0).g
            + Texture2DSampleLevel(Tex, TexSampler, at / 23.0 + 0.77, 5.0).g;
float worn = 1.0 + Wear * clamp((spots / (2.0 * mean) - 1.0) * 5.0, -0.8, 0.8);
return min(Color * lerp(1.0, thread, Threads) * worn * (1.0 + Fuzz * Edge), 0.9);
"""
RELIEF = PLACE + """
float3 n = UnpackNormalMap(Texture2DSample(Tex, TexSampler, at));
return normalize(float3(n.xy * NormalStrength, n.z));
"""
# x = shadow between the threads, y = roughness
SURFACE = PLACE + """
float2 a = Texture2DSample(Tex, TexSampler, at).rg;
float mean = Texture2DSampleLevel(Tex, TexSampler, float2(0.5, 0.5), 16.0).g;
return float3(lerp(1.0, a.x, 0.7), saturate(Roughness + a.y - mean), 0.0);
"""


def code(mat, title, text, pins, y):
    """A node with our own shader code. pins: {input name: node}."""
    inputs = []
    for name in pins:
        made = unreal.CustomInput()
        made.set_editor_property("input_name", name)
        inputs.append(made)
    custom = node(mat, unreal.MaterialExpressionCustom, -300, y, code=text.strip(), description=title,
                  output_type=OUT, inputs=inputs)
    for name, source in pins.items():
        link(source, custom, name)
    return custom


def channel(mat, source, red, y):
    mask = node(mat, unreal.MaterialExpressionComponentMask, -50, y, r=red, g=not red, b=False, a=False)
    link(source, mask)
    return mask


def main():
    pictures = {name: unreal.load_asset(DEFAULT_SET + suffix) for name, (suffix, _) in MAPS.items()}
    if None in pictures.values():                              # stop before touching the material
        raise SystemExit(f"[make_cloth_material] {DEFAULT_SET}* not found: run import_textures.py first")
    mat = empty_material(NAME)
    mat.set_editor_property("used_with_skeletal_mesh", True)
    maps = {name: node(mat, unreal.MaterialExpressionTextureObjectParameter, -700, -500 + row * 250, parameter_name=name,
                       texture=pictures[name], sampler_type=MAPS[name][1]) for row, name in enumerate(MAPS)}
    numbers = {name: number(mat, name, value, 300 + row * 90) for row, (name, value) in enumerate(NUMBERS.items())}
    place = {"UV": node(mat, unreal.MaterialExpressionTextureCoordinate, -900, 0), "TileSize": numbers["TileSize"]}
    color = node(mat, unreal.MaterialExpressionVectorParameter, -900, -300, parameter_name="Color",
                 default_value=unreal.LinearColor(0.2, 0.2, 0.2, 1.0))
    edge = node(mat, unreal.MaterialExpressionFresnel, -900, 200, exponent=3.0, base_reflect_fraction=0.0)
    cloth = code(mat, "Colour of the cloth", COLOUR, {"Tex": maps["ColorMap"], **place, "Color": color, "Edge": edge,
                 **{name: numbers[name] for name in ("Threads", "Wear", "Fuzz")}}, -500)
    relief = code(mat, "Relief", RELIEF, {"Tex": maps["NormalMap"], **place,
                                          "NormalStrength": numbers["NormalStrength"]}, -200)
    surface = code(mat, "Shadow and roughness", SURFACE, {"Tex": maps["ARMMap"], **place,
                                                          "Roughness": numbers["Roughness"]}, 100)
    shaded = node(mat, unreal.MaterialExpressionMultiply, 100, -400)
    link(cloth, shaded, "A")
    link(channel(mat, surface, True, 50), shaded, "B")
    output(shaded, PROP.MP_BASE_COLOR)
    output(relief, PROP.MP_NORMAL)
    output(channel(mat, surface, False, 150), PROP.MP_ROUGHNESS)
    finish(mat, NAME)


main()