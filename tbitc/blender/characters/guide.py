"""The guide of The Beast in the Cave: the man who finds the hero.

Build it through manage.py (build guide). Writes guide.blend next to this file,
with one skeleton and three meshes:
  SK_Guide_Body   everything below the head, with the strap for his can
  SK_Guide_Head   head and hair
  SK_Guide_Cap    on its own bone, so it can move or fall

What he carries are props of their own and hang on bones in Unreal:
  grip_l          the signal lantern (guide_lantern.py)
  holster         the revolver on his belt (guide_revolver.py)
  gun             the revolver in his right hand, once drawn
  can             the oil can at his left hip (guide_can.py)

His other files: guide_head.py, guide_clothes.py, guide_poses.py. What people
share is in tools\\blender\\people. Units: metres, Z up, feet on z = 0, facing -Y.
"""
import math
import sys
from pathlib import Path

from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools" / "blender")]  # his own files, the shared library
import guide_clothes  # noqa: E402
import guide_head  # noqa: E402
import guide_poses  # noqa: E402
from people import grips, hand, poser, skeleton  # noqa: E402
from people.figure import Figure  # noqa: E402
from props.holster import holster  # noqa: E402
from shapes import scene  # noqa: E402
from shapes.mesh import new_bmesh  # noqa: E402

OUT = HERE / "guide.blend"

SIZES = skeleton.Sizes(
    spine=(0.940, 1.010, 1.118, 1.246, 1.420, 1.551, 1.745),               # 1.745 m tall, a little shorter than the hero
    eyes=(0, -0.088, 1.634),
    collarbone=(0.020, 0.0, 1.396), shoulder=(0.162, 0.004, 1.379), upper_arm=0.286, forearm=0.260,
    hip=(0.088, 0.002, 0.911), knee=(0.097, -0.012, 0.490), ankle=(0.101, 0.010, 0.105),
    foot=(0.102, 0.004, 0), ball=(0, -0.115, 0.037), toe=(0, -0.190, 0.034), foot_turn=12.0)
CAN = Vector((0.262, -0.085, 0.955))                                        # the can's own origin, between its two eyes
CAN_FACES = math.radians(70)                                               # which way it looks: 0 ahead, 90 to his left
EXTRA_BONES = [("hat", "head", (0, 0.004, 1.674), (0, 0.004, 1.774)),
               ("can", "pelvis", CAN, CAN + Vector((0, 0, 0.10)))]
HOLSTER = guide_clothes.holster_place()

# Viewport colours only. Real materials live in Unreal (strict separation).
SLOTS = {
    "M_Guide_Jacket": (0.075, 0.068, 0.055, 1.0),   # worn brown-grey canvas
    "M_Guide_Shirt": (0.50, 0.47, 0.40, 1.0),
    "M_Guide_Trousers": (0.120, 0.125, 0.130, 1.0), # washed-out grey
    "M_Guide_Leather": (0.045, 0.026, 0.016, 1.0),  # belt, strap, holster
    "M_Guide_Boots": (0.055, 0.036, 0.024, 1.0),
    "M_Guide_Thread": (0.16, 0.12, 0.075, 1.0),     # seams and laces
    "M_Guide_Sole": (0.02, 0.015, 0.012, 1.0),
    "M_Guide_Buckle": (0.20, 0.17, 0.11, 1.0),      # all small metal: buckle, eyelets, boot nails
    "M_Guide_Cap": (0.060, 0.056, 0.050, 1.0),
    "M_Guide_Horn": (0.04, 0.025, 0.015, 1.0),
    "M_Guide_Skin": (0.50, 0.30, 0.21, 1.0),
    "M_Guide_Nails": (0.55, 0.38, 0.30, 1.0),
    "M_Guide_Hair": (0.16, 0.145, 0.13, 1.0),       # going grey
}


def strap(bm, leather):
    """It lies on the shirt and the jacket, so it has to know their shape."""
    under = new_bmesh()
    guide_clothes.shirt(under, 0, 0)
    guide_clothes.jacket(under, 0, 0)
    along = Vector((math.cos(CAN_FACES), math.sin(CAN_FACES), 0)) * 0.082    # its eyes sit on its two sides
    guide_clothes.strap(bm, [under], leather, CAN, (CAN - along, CAN + along))
    under.free()


def revolver_bones():
    """Where the revolver hangs: in the holster and in his right hand."""
    arm = skeleton.arm(SIZES, -1)
    along, thumb, palm = skeleton.hand_frame(arm, -1)
    drawn = grips.place(arm[2], along, thumb, palm, grips.REVOLVER_AT)
    turn = HOLSTER.to_3x3()
    return (skeleton.holder("holster", "pelvis", HOLSTER.translation, turn.col[0], turn.col[2])
            + skeleton.holder("gun", "hand_r", drawn, along, thumb))


def build_guide(col, mats):
    rig = skeleton.build(col, "Guide_Skeleton", SIZES, extra=[*EXTRA_BONES, *revolver_bones()])
    fig = Figure(col, mats, rig, "M_Guide_")

    head_skin, neck_skin = guide_head.head_and_neck()
    fig.keep("Head", ["Skin"], head_skin)
    fig.add("Hair", ["Hair"], guide_head.hair)
    head = fig.join("SK_Guide_Head")
    fig.add("Hat", ["Cap"], guide_clothes.flat_cap)
    cap = fig.join("SK_Guide_Cap")

    fig.keep("Neck", ["Skin"], neck_skin)
    fig.add("Shirt", ["Shirt", "Horn"], guide_clothes.shirt)
    fig.keep("Trousers", ["Trousers"], guide_clothes.trousers(), sharp=50.0)
    fig.add("Belt", ["Leather", "Buckle", "Trousers"], guide_clothes.belt)
    fig.add("Holster", ["Leather", "Buckle", "Thread"], lambda bm, *slots: holster(bm, HOLSTER, *slots))
    fig.add("Boots", ["Boots", "Sole", "Buckle", "Thread"], guide_clothes.boots)
    fig.add("Jacket", ["Jacket", "Horn"], guide_clothes.jacket)
    fig.add("Strap", ["Leather"], strap)
    for side, letter in ((1, "L"), (-1, "R")):
        arm = skeleton.arm(SIZES, side)
        fig.add(f"Sleeve_{letter}", ["Jacket", "Shirt", "Horn"],
                lambda bm, *slots: guide_clothes.sleeve(bm, arm, *slots, side))
        fig.keep(f"Hand_{letter}", ["Skin", "Nails"], hand.hand(arm[2], *skeleton.hand_frame(arm, side), faces=9000))
    body = fig.join("SK_Guide_Body")
    return rig, [body, head, cap]


def main():
    scene.reset_scene()
    rig, meshes = build_guide(scene.collection("Guide"), scene.make_slots(SLOTS))
    poser.store_all(rig, guide_poses.POSES)
    scene.save(OUT, meshes)
    print(f"=== skeleton: {len(rig.data.bones)} bones, {len(guide_poses.POSES)} poses")


if __name__ == "__main__":
    main()