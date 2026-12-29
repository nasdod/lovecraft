"""Build M_LanternShadow: the lantern's own shadow, drawn inside its light.

Run inside the Unreal editor:
  py "D:/lovecraft/tools/unreal/materials/generate/make_lantern_shadow.py"

It is a light function: a mask that Unreal multiplies the light by, 1 = full
light, 0 = none. The real wires are so close to the flame that normal shadows
come out wide and black, so the mask draws them instead, as soft as we like.
All angles are in degrees, seen from the middle of the flame:
  TankAngle, TankSoftness, TankStrength   the dark circle under the lantern
  RoofAngle, RoofStrength                 the same above it, from the metal top
  WireStrength, WireWidth                 four upright wires and two rings
  RingLow, RingHigh                       height of the rings, 0 = level with the flame
The values in use are in ../use_prop_materials.py (MI_Lantern_Shadow).
"""
import importlib
import sys
from pathlib import Path

import unreal

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import material_graph as graph  # noqa: E402

importlib.reload(graph)

NAME = "M_LanternShadow"
NUMBERS = {                                  # measured on the model in oil_lantern.py
    "TankAngle": 51.0, "TankSoftness": 7.0, "TankStrength": 0.95,
    "RoofAngle": 45.0, "RoofStrength": 0.8,
    "WireStrength": 0.3, "WireWidth": 4.0,
    "RingLow": -9.0, "RingHigh": 19.0,
}

# For a point light, UV wraps around it like a globe: U = around, V = pole to pole.
CODE = """
float around = UV.x * 360.0;
float fromTop = UV.y * 180.0;
float level = 90.0 - fromTop;
float tank = 1.0 - smoothstep(TankAngle - TankSoftness, TankAngle + TankSoftness, 180.0 - fromTop);
float roof = 1.0 - smoothstep(RoofAngle - TankSoftness, RoofAngle + TankSoftness, fromTop);
float aside = abs(frac(around / 90.0) - 0.5) * 90.0 * sin(radians(fromTop));
float wires = 1.0 - smoothstep(0.0, WireWidth, aside);
float low = 1.0 - smoothstep(0.0, WireWidth, abs(level - RingLow));
float high = 1.0 - smoothstep(0.0, WireWidth, abs(level - RingHigh));
float wire = max(wires, max(low, high)) * (1.0 - tank) * (1.0 - roof);
return (1.0 - TankStrength * tank) * (1.0 - RoofStrength * roof) * (1.0 - WireStrength * wire);
"""


def pin(name):
    made = unreal.CustomInput()
    made.set_editor_property("input_name", name)
    return made


def main():
    mat = graph.empty_material(NAME)
    mat.set_editor_property("material_domain", unreal.MaterialDomain.MD_LIGHT_FUNCTION)
    mask = graph.node(mat, unreal.MaterialExpressionCustom, -300, 0, code=CODE.strip(),
                      description="Lantern shadow", output_type=unreal.CustomMaterialOutputType.CMOT_FLOAT1,
                      inputs=[pin(name) for name in ("UV", *NUMBERS)])
    graph.link(graph.node(mat, unreal.MaterialExpressionTextureCoordinate, -700, -100), mask, "UV")
    for row, (name, value) in enumerate(NUMBERS.items()):
        graph.link(graph.number(mat, name, value, row * 100), mask, name)
    graph.output(mask, unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    graph.finish(mat, NAME)


main()