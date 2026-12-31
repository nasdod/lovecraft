"""The look of every prop material: one Material Instance per Blender slot.

Run inside the Unreal editor, after make_prop_materials.py:
  py "D:/lovecraft/tools/unreal/materials/use_prop_materials.py"

M_Lantern_Metal in Blender becomes MI_Lantern_Metal in /Game/Materials/Props.
Missing instances are created; the values in LOOKS are set again on every run,
so copy numbers you tuned by hand back here. A new prop only needs new lines.
"""
import importlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))  # so Unreal finds the file beside this one
import material_instances  # noqa: E402

FOLDER = "/Game/Materials/Props"

# instance: (master, Color, numbers)
LOOKS = {
    "MI_Lantern_Metal": ("M_PropSolid", (0.020, 0.020, 0.022), {"Roughness": 0.45, "Metallic": 0.0}),  # black lacquer
    "MI_Lantern_Brass": ("M_PropSolid", (0.72, 0.48, 0.20), {"Roughness": 0.38, "Metallic": 1.0}),
    "MI_Lantern_Wood": ("M_PropSolid", (0.12, 0.060, 0.030), {"Roughness": 0.60, "Metallic": 0.0}),
    "MI_Lantern_Glass": ("M_PropGlass", (1.0, 0.65, 0.35), {"Glow": 3.0, "Opacity": 0.03, "EdgeOpacity": 0.35}),
    "MI_Lantern_Flame": ("M_PropFlame", (1.0, 0.45, 0.12), {"Brightness": 30.0}),
    "MI_SignalLamp_Bronze": ("M_PropWorn", (0.0028, 0.0055, 0.013), {     # Ars's look: nearly black, blue against the orange flame
        "GrimeColor": (0.0, 0.0, 0.0), "DustColor": (0.056, 0.048, 0.042), "Grime": 0.5, "Dust": 0.5,
        "PatchSize": 3.5, "FootZ": -33.5, "FootHeight": 6.0, "Roughness": 0.42, "Metallic": 0.45}),
    "MI_SignalLamp_Brass": ("M_PropWorn", (0.34, 0.27, 0.17), {           # the ring round the lens
        "GrimeColor": (0.017, 0.022, 0.032), "DustColor": (0.115, 0.115, 0.12), "Grime": 0.42, "Dust": 0.3,
        "PatchSize": 3.5, "Roughness": 0.40, "Metallic": 0.8}),
    "MI_SignalLamp_Reflector": ("M_PropSolid", (0.60, 0.57, 0.50), {"Roughness": 0.35, "Metallic": 1.0}),
    "MI_SignalLamp_Lens": ("M_PropGlass", (1.0, 0.30, 0.03), {"Glow": 1.2, "Opacity": 0.5, "EdgeOpacity": 0.10}),
    "MI_Lantern_Shadow": ("M_LanternShadow", None, {      # angles in degrees, see make_lantern_shadow.py
        "TankAngle": 21.0, "TankSoftness": 7.0, "TankStrength": 0.95,    # 51 on the model, 21 looks better
        "RoofAngle": 45.0, "RoofStrength": 0.8,
        "WireStrength": 0.3, "WireWidth": 4.0, "RingLow": -9.0, "RingHigh": 19.0}),
    "MI_Revolver_Nickel": ("M_PropWorn", (0.130, 0.180, 0.330), {     # old nickel with rust; bluish against the orange flame
        "GrimeColor": (0.022, 0.018, 0.018), "DustColor": (0.070, 0.075, 0.090), "Grime": 0.33, "Dust": 0.25,
        "PatchSize": 1.0, "Streaks": 0.0, "Roughness": 0.34, "Metallic": 0.7}),
    "MI_Revolver_Steel": ("M_PropWorn", (0.020, 0.026, 0.042), {      # hammer and trigger
        "GrimeColor": (0.012, 0.010, 0.010), "DustColor": (0.050, 0.050, 0.055), "Grime": 0.33, "Dust": 0.1,
        "PatchSize": 0.8, "Streaks": 0.0, "Roughness": 0.45, "Metallic": 0.6}),
    "MI_Revolver_Grip": ("M_PropWorn", (0.005, 0.007, 0.012), {       # black hard rubber
        "GrimeColor": (0.005, 0.007, 0.012), "DustColor": (0.030, 0.030, 0.033), "Grime": 0.0, "Dust": 0.3,
        "PatchSize": 2.0, "Roughness": 0.45, "Metallic": 0.0}),
    "MI_TinCan_Tin": ("M_PropWorn", (0.075, 0.100, 0.180), {          # the guide's can
        "GrimeColor": (0.020, 0.016, 0.015), "DustColor": (0.060, 0.060, 0.065), "Grime": 0.38, "Dust": 0.5,
        "PatchSize": 2.5, "FootZ": -15.0, "FootHeight": 5.0, "Streaks": 0.0, "Roughness": 0.45, "Metallic": 0.6}),
}

importlib.reload(material_instances).apply(LOOKS, FOLDER)
