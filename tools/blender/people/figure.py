"""Puts a person together: every part is tied to the bones, then parts become one mesh."""
import bpy

from people import weights
from shapes.mesh import finish, new_bmesh


class Figure:
    """Builds the garments one by one, ties each to the bones, then joins them."""

    def __init__(self, col, mats, rig, prefix):
        """mats: {slot name: material}. prefix: how this person's slots start, like M_Hero_."""
        self.col, self.mats, self.rig, self.prefix, self.parts = col, mats, rig, prefix, []

    def add(self, name, slots, build, sharp=50.0):
        """A part drawn by build(bm, slot numbers...). The name picks its rule in weights.py."""
        bm = new_bmesh()
        build(bm, *range(len(slots)))
        self.keep(name, slots, bm, sharp)

    def keep(self, name, slots, bm, sharp=180.0):
        """A part that is already a finished bmesh."""
        obj = finish(bm, name, self.col, [self.mats[self.prefix + s] for s in slots], sharp_angle=sharp)
        weights.attach(obj, name, self.rig)
        self.parts.append(obj)

    def join(self, name):
        """One mesh out of all parts so far, moved by the skeleton."""
        bpy.ops.object.select_all(action="DESELECT")
        for obj in self.parts:
            obj.select_set(True)
        whole = self.parts[0]
        bpy.context.view_layer.objects.active = whole
        bpy.ops.object.join()
        whole.name = whole.data.name = name
        whole.parent = self.rig
        whole.modifiers.new("Armature", "ARMATURE").object = self.rig
        self.parts = []
        return whole