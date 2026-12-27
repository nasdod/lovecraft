"""Build the rock master material /Game/Materials/M_CaveRock from one texture set.

Run inside the Unreal editor, after import_textures.py:
  py "D:/lovecraft/tools/unreal/materials/generate/make_rock_material.py" cliff_side

Triplanar projection: the texture is projected from the three world axes and
blended by the direction the surface faces, so the meshes need no UVs and the
rock layers stay horizontal on every wall.

This script owns M_CaveRock: a re-run rebuilds its graph from scratch. Tune the
look in the Material Instances (MI_*), whose values survive a re-run.
"""
import sys

import unreal

FOLDER = "/Game/Materials"
NAME = "M_CaveRock"
PATH = f"{FOLDER}/{NAME}"
TEXTURE_ROOT = "/Game/Textures"

mel = unreal.MaterialEditingLibrary

# Parameters every Material Instance can change: name -> default.
SCALARS = {
    "Roughness": 0.85,       # average roughness; the texture varies around it
    "TileSize": 360.0,       # cm covered by one texture repeat (real size is 180)
    "NormalStrength": 1.0,   # 0 = flat, 1 = as scanned, 2 = exaggerated
    "Desaturation": 0.6,     # 1 = pure grey variation
    "Cavity": 0.6,           # how much the cracks darken
    "Variation": 0.2,        # large light/dark patches, hides the repeat
    "LayerWave": 25.0,       # cm the layers rise and fall over ~26 m
    "BlendSharpness": 40.0,   # higher = harder seam between projections
    "SoftSides": 0.0,        # 1 = pick the projection by the direction in the UV map (texture_blend.py)
    "FadeStart": 0.0,        # cm along Unreal's Y where Color starts turning into ColorFar
    "FadeLength": 0.0,       # cm the change takes; 0 = no fade, Color everywhere
}

# Shared by all three nodes. P = world position (cm), N = world normal.
# Shared by all three nodes. P = world position (cm), N = world normal.
# D = the direction that picks the projection: the flat face's own, or the
# average of the rock around it, which changes softly from face to face.
PROJECTION = """
float3 D = normalize(N);
if (SoftSides > 0.5)
{
    float2 side = UV * 2.0 - 1.0;
    float3 around = float3(side, sqrt(saturate(1.0 - dot(side, side))) + 0.0001);
    float ledge = smoothstep(0.75, 0.92, abs(D.z));       // clear ledges keep their own top view
    D = normalize(lerp(around, float3(0.0, 0.0, 1.0), ledge));
}
float3 w = pow(max(abs(D), 0.0001), BlendSharpness);
w /= w.x + w.y + w.z;
float3 q = P;
q.z += LayerWave * sin(P.x / 420.0) * sin(P.y / 530.0 + 1.0);
q /= TileSize;
float2 uvX = float2(q.y + (D.x > 0.0 ? 0.43 : 0.0), -q.z);
float2 uvY = float2(q.x + (D.y > 0.0 ? 0.80 : 0.37), -q.z);
float2 uvZ = q.xy;
"""

# Dividing by the smallest mip (= the texture's average) removes the orange,
# so the Color parameter alone decides the average colour of the rock.
COLOUR_CODE = PROJECTION + """
float3 c = Texture2DSample(Tex, TexSampler, uvX).rgb * w.x
         + Texture2DSample(Tex, TexSampler, uvY).rgb * w.y
         + Texture2DSample(Tex, TexSampler, uvZ).rgb * w.z;
c /= max(Texture2DSampleLevel(Tex, TexSampler, float2(0.5, 0.5), 16.0).rgb, 0.02);
c = lerp(c, dot(c, float3(0.333, 0.333, 0.333)).xxx, Desaturation);
c *= 1.0 + Variation * sin(P.x / 310.0 + P.z / 270.0) * sin(P.y / 350.0 - P.z / 430.0);
float fade = FadeLength > 0.0 ? smoothstep(0.0, 1.0, (P.y - FadeStart) / FadeLength) : 0.0;
return min(c * lerp(Tint, TintFar, fade), 0.9);
"""

# Each projection tilts the real surface normal along the world axes it uses.
NORMAL_CODE = PROJECTION + """
float2 nx = UnpackNormalMap(Texture2DSample(Tex, TexSampler, uvX)).xy * w.x;
float2 ny = UnpackNormalMap(Texture2DSample(Tex, TexSampler, uvY)).xy * w.y;
float2 nz = UnpackNormalMap(Texture2DSample(Tex, TexSampler, uvZ)).xy * w.z;
float3 tilt = float3(ny.x + nz.x, nx.x + nz.y, -(nx.y + ny.y));
return normalize(normalize(N) + NormalStrength * tilt);
"""

# ARM = ambient occlusion (R), roughness (G), metal (B, unused).
# Returns x = crack darkening, y = roughness.
SURFACE_CODE = PROJECTION + """
float2 a = Texture2DSample(Tex, TexSampler, uvX).rg * w.x
         + Texture2DSample(Tex, TexSampler, uvY).rg * w.y
         + Texture2DSample(Tex, TexSampler, uvZ).rg * w.z;
float mean = Texture2DSampleLevel(Tex, TexSampler, float2(0.5, 0.5), 16.0).g;
return float3(lerp(1.0, a.x, Cavity), saturate(Roughness + a.y - mean), 0.0);
"""

COMMON_INPUTS = ["Tex", "P", "N", "UV", "TileSize", "LayerWave", "BlendSharpness", "SoftSides"]


def link(source, target, pin):
    if not mel.connect_material_expressions(source, "", target, pin):
        raise RuntimeError(f"[make_rock] could not connect {source.get_name()} to pin '{pin}'")


def link_output(source, prop):
    if not mel.connect_material_property(source, "", prop):
        raise RuntimeError(f"[make_rock] could not connect {source.get_name()} to {prop}")


def load_texture(texture_set, suffix):
    path = f"{TEXTURE_ROOT}/{texture_set}/T_{texture_set}_{suffix}"
    texture = unreal.load_asset(path)
    if texture is None:
        raise SystemExit(f"[make_rock] {path} not found: run import_textures.py first")
    return texture


def get_empty_material():
    if unreal.EditorAssetLibrary.does_asset_exist(PATH):
        mat = unreal.load_asset(PATH)
        for _ in range(20):                  # some engine versions skip nodes in one pass
            if mel.get_num_material_expressions(mat) == 0:
                break
            mel.delete_all_material_expressions(mat)
        return mat
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    return tools.create_asset(NAME, FOLDER, unreal.Material, unreal.MaterialFactoryNew())


def texture_node(mat, name, texture, sampler, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionTextureObjectParameter, -900, y)
    node.set_editor_property("parameter_name", name)
    node.set_editor_property("texture", texture)
    node.set_editor_property("sampler_type", sampler)
    return node


def make_sources(mat):
    """World position, world normal and every parameter: {pin name: node}."""
    nodes = {
        "P": mel.create_material_expression(mat, unreal.MaterialExpressionWorldPosition, -1300, -200),
        "N": mel.create_material_expression(mat, unreal.MaterialExpressionVertexNormalWS, -1300, -100),
        "UV": mel.create_material_expression(mat, unreal.MaterialExpressionTextureCoordinate, -1500, -100),
    }
    tint = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1300, 0)
    tint.set_editor_property("parameter_name", "Color")     # same name as in M_Blockout
    tint.set_editor_property("default_value", unreal.LinearColor(0.45, 0.45, 0.47, 1.0))
    nodes["Tint"] = tint
    far = mel.create_material_expression(mat, unreal.MaterialExpressionVectorParameter, -1500, 0)
    far.set_editor_property("parameter_name", "ColorFar")   # only used where FadeLength > 0
    far.set_editor_property("default_value", unreal.LinearColor(0.45, 0.45, 0.47, 1.0))
    nodes["TintFar"] = far
    for i, (name, value) in enumerate(SCALARS.items()):
        node = mel.create_material_expression(mat, unreal.MaterialExpressionScalarParameter, -1300, 220 + i * 90)
        node.set_editor_property("parameter_name", name)
        node.set_editor_property("default_value", value)
        nodes[name] = node
    return nodes


def code_node(mat, title, code, texture, extra_inputs, sources, y):
    node = mel.create_material_expression(mat, unreal.MaterialExpressionCustom, -500, y)
    pins = []
    for name in COMMON_INPUTS + extra_inputs:
        pin = unreal.CustomInput()
        pin.set_editor_property("input_name", name)
        pins.append(pin)
    node.set_editor_property("description", title)
    node.set_editor_property("output_type", unreal.CustomMaterialOutputType.CMOT_FLOAT3)
    node.set_editor_property("inputs", pins)
    node.set_editor_property("code", code.strip())
    for name in COMMON_INPUTS + extra_inputs:
        link(texture if name == "Tex" else sources[name], node, name)
    return node


def channel(mat, source, name, y):
    mask = mel.create_material_expression(mat, unreal.MaterialExpressionComponentMask, -200, y)
    for c in "rgba":
        mask.set_editor_property(c, c == name)
    link(source, mask, "")
    return mask


def build(mat, texture_set):
    sampler = unreal.MaterialSamplerType
    colour_tex = texture_node(mat, "ColorMap", load_texture(texture_set, "Diff"), sampler.SAMPLERTYPE_COLOR, -300)
    normal_tex = texture_node(mat, "NormalMap", load_texture(texture_set, "Normal"), sampler.SAMPLERTYPE_NORMAL, 100)
    arm_tex = texture_node(mat, "ARMMap", load_texture(texture_set, "ARM"), sampler.SAMPLERTYPE_MASKS, 500)
    sources = make_sources(mat)

    colour = code_node(mat, "Triplanar colour", COLOUR_CODE, colour_tex,
                       ["Tint", "TintFar", "FadeStart", "FadeLength", "Desaturation", "Variation"], sources, -300)
    normal = code_node(mat, "Triplanar normal", NORMAL_CODE, normal_tex, ["NormalStrength"], sources, 100)
    surface = code_node(mat, "Cracks and roughness", SURFACE_CODE, arm_tex,
                        ["Cavity", "Roughness"], sources, 500)

    base = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, 0, -300)
    link(colour, base, "A")
    link(channel(mat, surface, "r", 400), base, "B")

    mat.set_editor_property("tangent_space_normal", False)   # our normal is in world space
    link_output(base, unreal.MaterialProperty.MP_BASE_COLOR)
    link_output(normal, unreal.MaterialProperty.MP_NORMAL)
    link_output(channel(mat, surface, "g", 550), unreal.MaterialProperty.MP_ROUGHNESS)


def main():
    if len(sys.argv) < 2:
        raise SystemExit('[make_rock] usage: py "make_rock_material.py" <texture set, e.g. cliff_side>')
    texture_set = sys.argv[1]
    for suffix in ("Diff", "Normal", "ARM"):
        load_texture(texture_set, suffix)       # stop before touching the material
    mat = get_empty_material()
    build(mat, texture_set)
    errors = mel.recompile_material(mat)
    for error in errors or []:
        unreal.log_error(f"[make_rock] {error}")
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    unreal.log(f"[make_rock] built {PATH} from {texture_set}, {len(errors or [])} compile error(s)")


main()