"""Build the three master materials for props in /Game/Materials.

Run inside the Unreal editor:
  py "D:/lovecraft/tools/unreal/materials/generate/make_prop_materials.py"

  M_PropSolid  metal, painted tin, wood     Color, Roughness, Metallic
  M_PropGlass  thin clear glass             Color, Glow, Opacity, EdgeOpacity
  M_PropFlame  a flame that only gives light, soft at its edge   Color, Brightness

This script owns the masters: a re-run rebuilds their graphs. The look of each
prop is in the Material Instances, see ../use_prop_materials.py.
"""
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
from material_graph import empty_material, finish, link, node, number, output  # noqa: E402

PROP = unreal.MaterialProperty


def colour(mat, value):
    return node(mat, unreal.MaterialExpressionVectorParameter, -700, -200,
                parameter_name="Color", default_value=unreal.LinearColor(*value, 1.0))

def build_solid(mat):
    output(colour(mat, (0.5, 0.5, 0.5)), PROP.MP_BASE_COLOR)
    output(number(mat, "Roughness", 0.5, 0), PROP.MP_ROUGHNESS)
    output(number(mat, "Metallic", 0.0, 100), PROP.MP_METALLIC)
    mat.set_editor_property("used_with_skeletal_mesh", True) 

def build_glass(mat):
    """Nearly invisible from the front, a warm rim at the edges, like a globe with a flame inside.

    Unlit on purpose: the light is only 5 cm away, so lit glass turns solid white.
    Glow is the flame's light in the glass: set it to 0 when the flame dies.
    """
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    mat.set_editor_property("two_sided", True)
    glow = node(mat, unreal.MaterialExpressionMultiply, -300, -100)
    link(colour(mat, (1.0, 0.65, 0.35)), glow, "A")
    link(number(mat, "Glow", 3.0, 0), glow, "B")
    output(glow, PROP.MP_EMISSIVE_COLOR)
    mix = node(mat, unreal.MaterialExpressionLinearInterpolate, -300, 150)
    link(number(mat, "Opacity", 0.03, 100), mix, "A")
    link(number(mat, "EdgeOpacity", 0.35, 200), mix, "B")
    link(node(mat, unreal.MaterialExpressionFresnel, -700, 300, exponent=3.0, base_reflect_fraction=0.0), mix, "Alpha")
    output(mix, PROP.MP_OPACITY)

def build_flame(mat):
    """Adds light to what is behind it; brightest in the middle, gone at the edge."""
    mat.set_editor_property("blend_mode", unreal.BlendMode.BLEND_ADDITIVE)
    mat.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    bright = node(mat, unreal.MaterialExpressionMultiply, -400, -100)
    link(colour(mat, (1.0, 0.45, 0.12)), bright, "A")
    link(number(mat, "Brightness", 30.0, 0), bright, "B")
    middle = node(mat, unreal.MaterialExpressionOneMinus, -400, 150)
    link(node(mat, unreal.MaterialExpressionFresnel, -700, 150, exponent=1.5, base_reflect_fraction=0.0), middle)
    glow = node(mat, unreal.MaterialExpressionMultiply, -200, 0)
    link(bright, glow, "A")
    link(middle, glow, "B")
    output(glow, PROP.MP_EMISSIVE_COLOR)


MASTERS = {"M_PropSolid": build_solid, "M_PropGlass": build_glass, "M_PropFlame": build_flame}


def main():
    for name, build in MASTERS.items():
        mat = empty_material(name)
        build(mat)
        finish(mat, name)


main()