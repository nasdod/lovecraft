"""How a hand holds particular things: where each finger goes, and where the thing sits in the hand.

All points are measured on the hand itself, in metres: (from the wrist towards
the fingers, towards the thumb, out of the palm). For each finger: its middle
joint, its last joint and its tip. They were fitted to the real models, so the
fingers touch the thing and don't go through it. Poser.hold() uses them.
"""
from mathutils import Vector

# A round handle that lies in the hooked fingers. It is held at the bone grip_l or grip_r.
LANTERN_HANDLE = {
    "index": ((0.1234, 0.030, 0.0281), (0.1024, 0.030, 0.0433), (0.0832, 0.030, 0.0348)),
    "middle": ((0.1161, 0.010, 0.0425), (0.0868, 0.010, 0.0492), (0.0762, 0.010, 0.0300)),
    "ring": ((0.1165, -0.010, 0.0349), (0.0907, -0.010, 0.0458), (0.0720, -0.010, 0.0363)),
    "pinky": ((0.1110, -0.029, 0.0170), (0.1038, -0.029, 0.0367), (0.0859, -0.029, 0.0376)),
    "thumb": ((0.0480, 0.047, 0.0280), (0.0660, 0.049, 0.0500), (0.0880, 0.038, 0.0580)),
}

# props\\oil_lantern.py: the turned wooden grip of the hero's lantern, thicker than the strap above.
WOODEN_HANDLE = {
    "index": ((0.1182, 0.030, 0.0335), (0.0948, 0.030, 0.0449), (0.0767, 0.030, 0.0344)),
    "middle": ((0.1203, 0.010, 0.0400), (0.0919, 0.010, 0.0497), (0.0766, 0.010, 0.0339)),
    "ring": ((0.1193, -0.010, 0.0324), (0.0946, -0.010, 0.0456), (0.0766, -0.010, 0.0348)),
    "pinky": ((0.1095, -0.029, 0.0195), (0.0972, -0.029, 0.0365), (0.0797, -0.029, 0.0409)),
    "thumb": ((0.0480, 0.047, 0.0280), (0.0650, 0.049, 0.0510), (0.0870, 0.039, 0.0610)),
}

# props\\revolver.py: the hand high on the grip, three fingers under the guard, the first on the trigger.
REVOLVER = {
    "index": ((0.1325, 0.0258, 0.0063), (0.1407, 0.0209, 0.0305), (0.1363, 0.0182, 0.0508)),
    "middle": ((0.0796, 0.0044, 0.0454), (0.0518, 0.0026, 0.0566), (0.0352, 0.0026, 0.0422)),
    "ring": ((0.0768, -0.0151, 0.0416), (0.0557, -0.0168, 0.0599), (0.0383, -0.0168, 0.0482)),
    "pinky": ((0.0729, -0.0357, 0.0333), (0.0648, -0.0378, 0.0526), (0.0469, -0.0378, 0.0501)),
    "thumb": ((0.0423, 0.0433, 0.0367), (0.0680, 0.0508, 0.0508), (0.0899, 0.0477, 0.0542)),
}
REVOLVER_AT = (0.056, 0.006, 0.029)    # its origin; the barrel runs along the hand, the sights are on the thumb's side


def place(wrist, along, thumb, palm, at):
    """A point measured on the hand -> where it is in space."""
    return Vector(wrist) + along * at[0] + thumb * at[1] + palm * at[2]