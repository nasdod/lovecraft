"""The hero of The Beast in the Cave: one body for first and third person.

Build it through manage.py (build hero). Writes hero.blend next to this file,
with one skeleton and three meshes:
  SK_Hero_Body   everything below the head
  SK_Hero_Head   head and hair: hidden from the first-person camera, but its
                 shadow stays
  SK_Hero_Hat    hidden in the same way while he wears it, and shown when it falls

Only what is his own is here: sizes, colours, assembly. His other files:
hero_head.py, hero_clothes.py, hero_poses.py. Everything a person shares with
other people is in tools\\blender\\people, and general shapes in tools\\blender\\shapes.

Lovecraft tells us he is healthy and vigorous, and that the guide clutches his
"coatsleeve" at the end. The clothes follow Ars's photo of Mammoth Cave guides.
Units: metres, Z up, feet on z = 0, facing -Y.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[2] / "tools" / "blender")]  # his own files, the shared library
import hero_clothes  # noqa: E402
import hero_head  # noqa: E402
import hero_poses  # noqa: E402
from people import hand, poser, skeleton  # noqa: E402
from people.figure import Figure  # noqa: E402
from shapes import scene  # noqa: E402

OUT = HERE / "hero.blend"

SIZES = skeleton.Sizes(
    spine=(0.960, 1.030, 1.140, 1.270, 1.450, 1.585, 1.780),               # 1.78 m tall
    eyes=(0, -0.088, 1.668),
    collarbone=(0.020, 0.0, 1.425), shoulder=(0.166, 0.004, 1.408), upper_arm=0.290, forearm=0.262,
    hip=(0.090, 0.002, 0.930), knee=(0.099, -0.012, 0.500), ankle=(0.103, 0.010, 0.095),
    foot=(0.104, 0.004, 0), ball=(0, -0.115, 0.025), toe=(0, -0.190, 0.022))
HAT_BONE = ("hat", "head", (0, 0.004, 1.708), (0, 0.004, 1.808))          # lets the hat slip and fall

# Viewport colours only. Real materials live in Unreal (strict separation).
SLOTS = {
    "M_Hero_Jacket": (0.028, 0.038, 0.060, 1.0),    # faded deep blue
    "M_Hero_Waistcoat": (0.17, 0.110, 0.045, 1.0),  # muted mustard
    "M_Hero_Trousers": (0.085, 0.070, 0.055, 1.0),  # grey-brown
    "M_Hero_Linen": (0.60, 0.55, 0.46, 1.0),
    "M_Hero_Leather": (0.05, 0.025, 0.015, 1.0),
    "M_Hero_Sole": (0.02, 0.015, 0.012, 1.0),
    "M_Hero_Felt": (0.060, 0.045, 0.032, 1.0),
    "M_Hero_Ribbon": (0.015, 0.012, 0.010, 1.0),
    "M_Hero_Horn": (0.04, 0.025, 0.015, 1.0),
    "M_Hero_Skin": (0.58, 0.36, 0.26, 1.0),
    "M_Hero_Nails": (0.66, 0.45, 0.36, 1.0),
    "M_Hero_Hair": (0.035, 0.020, 0.012, 1.0),
}

def build_hero(col, mats):
    rig = skeleton.build(col, "Hero_Skeleton", SIZES, extra=[HAT_BONE])
    fig = Figure(col, mats, rig, "M_Hero_")

    head_skin, neck_skin = hero_head.head_and_neck()
    fig.keep("Head", ["Skin"], head_skin)
    fig.add("Hair", ["Hair"], hero_head.hair)
    head = fig.join("SK_Hero_Head")
    fig.add("Hat", ["Felt", "Ribbon"], hero_clothes.soft_hat)
    hat = fig.join("SK_Hero_Hat")

    fig.keep("Neck", ["Skin"], neck_skin)
    fig.add("Shirt", ["Linen", "Horn"], hero_clothes.shirt)
    fig.add("Waistcoat", ["Waistcoat", "Horn"], hero_clothes.waistcoat)
    fig.keep("Trousers", ["Trousers"], hero_clothes.trousers(), sharp=50.0)
    fig.add("Boots", ["Leather", "Sole"], hero_clothes.boots)
    fig.add("Jacket", ["Jacket", "Horn"], hero_clothes.jacket)
    for side, letter in ((1, "L"), (-1, "R")):
        arm = skeleton.arm(SIZES, side)
        fig.add(f"Sleeve_{letter}", ["Jacket", "Linen", "Horn"],
                lambda bm, *slots: hero_clothes.sleeve(bm, arm, *slots, side))
        fig.keep(f"Hand_{letter}", ["Skin", "Nails"], hand.hand(arm[2], *skeleton.hand_frame(arm, side), faces=9000))
    body = fig.join("SK_Hero_Body")
    return rig, [body, head, hat]

def main():
    scene.reset_scene()
    rig, meshes = build_hero(scene.collection("Hero"), scene.make_slots(SLOTS))
    poser.store_all(rig, hero_poses.POSES)
    scene.save(OUT, meshes)
    print(f"=== skeleton: {len(rig.data.bones)} bones, {len(hero_poses.POSES)} poses")


if __name__ == "__main__":
    main()