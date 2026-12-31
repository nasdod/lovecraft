"""Tools for posing a person: point a bone, lean, close a fist, store poses as actions.

A pose is a function that gets a Poser and says where each limb points, in the
person's own space: -Y ahead, +X to their left, +Z up.
"""
import bpy
from mathutils import Matrix, Vector

from people.grips import place

CLOSED = (46, 54, 38)                  # extra bend per finger joint to close a fist


class Poser:
    def __init__(self, rig):
        self.rig, self.bones = rig, rig.pose.bones

    def clear(self):
        for bone in self.bones:
            bone.rotation_mode = "QUATERNION"
            bone.matrix_basis = Matrix()
        bpy.context.view_layer.update()

    def _turn(self, bone, rotation):
        spot = Matrix.Translation(bone.head)
        bone.matrix = spot @ rotation.to_matrix().to_4x4() @ spot.inverted() @ bone.matrix
        bpy.context.view_layer.update()

    def aim(self, name, direction, palm=None):
        """Point a bone along a direction; palm = where its palm side should face."""
        bone = self.bones[name]
        self._turn(bone, (bone.tail - bone.head).rotation_difference(Vector(direction)))
        if palm:
            axis = (bone.tail - bone.head).normalized()
            now = bone.matrix.to_3x3() @ Vector((0, 0, 1))
            want = Vector(palm)
            now, want = (now - axis * now.dot(axis)).normalized(), (want - axis * want.dot(axis)).normalized()
            self._turn(bone, now.rotation_difference(want))

    def lean(self, name, degrees, axis="X"):
        """Turn a bone about one of the person's axes. X, positive: bend forward."""
        self._turn(self.bones[name], Matrix.Rotation(degrees * 0.0174533, 3, axis).to_quaternion())

    def move(self, name, by):
        bone = self.bones[name]
        bone.matrix = Matrix.Translation(by) @ bone.matrix
        bpy.context.view_layer.update()

    def fingers(self, s, bend, thumb_across=1.0):
        """Close the hand: fingers bend towards the palm, the thumb comes across (0 to 1)."""
        hand = self.bones[f"hand_{s}"]
        for finger in ("index", "middle", "ring", "pinky"):
            for k, degrees in enumerate(bend, 1):
                bone = self.bones[f"{finger}_0{k}_{s}"]
                ahead = (hand.tail - hand.head).normalized()
                palm = hand.matrix.to_3x3() @ Vector((0, 0, 1))
                self._turn(bone, Matrix.Rotation(degrees * 0.0174533, 3, ahead.cross(palm)).to_quaternion())
        ahead = (hand.tail - hand.head).normalized()
        palm = (hand.matrix.to_3x3() @ Vector((0, 0, 1))).normalized()
        thumb = self.bones[f"thumb_01_{s}"]
        side = (thumb.tail - thumb.head)
        side = (side - ahead * side.dot(ahead) - palm * side.dot(palm)).normalized()
        for k, (a, t, p) in enumerate(((0.62, 0.34, 0.70), (0.74, -0.34, 0.58), (0.52, -0.80, 0.30)), 1):
            bone = self.bones[f"thumb_0{k}_{s}"]
            now = (bone.tail - bone.head).normalized()
            self.aim(bone.name, now.lerp(ahead * a + side * t + palm * p, thumb_across))

    def hold(self, s, grip):
        """Put every finger of a hand where a grip from grips.py wants it."""
        hand, fist = self.bones[f"hand_{s}"], self.bones[f"grip_{s}"]
        along = (hand.tail - hand.head).normalized()
        thumb = (fist.tail - fist.head).normalized()
        palm = (hand.matrix.to_3x3() @ Vector((0, 0, 1))).normalized()
        for finger, points in grip.items():
            for k, point in enumerate(points, 1):
                bone = self.bones[f"{finger}_0{k}_{s}"]
                self.aim(bone.name, place(hand.head, along, thumb, palm, point) - bone.head)


def store_all(rig, poses):
    """Save every pose of {name: pose function} as an action, then go back to the rest pose."""
    poser = Poser(rig)
    rig.animation_data_create()
    for name, shape in poses.items():
        poser.clear()
        action = bpy.data.actions.new(name)
        action.use_fake_user = True                        # keep it in the file though nothing uses it
        rig.animation_data.action = action
        shape(poser)
        for bone in rig.pose.bones:
            bone.keyframe_insert("rotation_quaternion", frame=1)
            if bone.name == "pelvis":
                bone.keyframe_insert("location", frame=1)
    rig.animation_data.action = None
    poser.clear()