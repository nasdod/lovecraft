"""Tells Unreal's rock shader which way the surface faces in general, bumps ignored.

The shader projects one texture from three sides and picks the side by the way
the surface faces. On low poly rock each flat face picks for itself, and two
neighbours that pick differently meet in a hard line, like pasted paper.
Here every corner of every face gets the average direction of the rock around
it, so the texture changes softly instead. Only rock that faces roughly the same
way counts: a ledge and the wall under it keep their own directions, otherwise
the texture would be stretched into stripes along the edge.

It is stored in the mesh's UV map (the rock needs no real UVs):
U = (x + 1) / 2, V = (y + 1) / 2 of the direction. make_rock_material.py reads it.
"""
import numpy as np
from mathutils.kdtree import KDTree

LAYER = "RockDirection"
REACH = 0.7                 # metres of rock averaged around a corner
SMALL = 0.15                # on a stone: at most this share of its size
SAME, OTHER = 25.0, 65.0    # degrees between two faces: up to SAME counts fully, from OTHER not at all


def pieces(mesh):
    """Which connected piece every vertex belongs to, so stones don't mix."""
    parent = list(range(len(mesh.vertices)))

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        a, b = (root(i) for i in edge.vertices)
        parent[a] = b
    return np.array([root(i) for i in range(len(parent))])


def reaches(points, piece):
    """Averaging distance for every vertex: REACH, or less on small stones."""
    out = np.empty(len(points))
    for p in np.unique(piece):
        mine = piece == p
        out[mine] = min(REACH, SMALL * np.linalg.norm(np.ptp(points[mine], axis=0)))
    return np.maximum(out, 0.001)


def likeness(cosines):
    """1 for faces that point the same way, 0 for very different ones, soft between."""
    low, high = np.cos(np.radians((OTHER, SAME)))
    t = np.clip((cosines - low) / (high - low), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def directions(mesh):
    """The average direction at every face corner (loop). Big faces count for more."""
    points = np.array([v.co[:] for v in mesh.vertices])
    normals = np.array([f.normal[:] for f in mesh.polygons])
    areas = np.array([f.area for f in mesh.polygons])
    around = [[] for _ in points]                       # faces and corners at every vertex
    for face in mesh.polygons:
        for vertex, loop in zip(face.vertices, face.loop_indices):
            around[vertex].append((face.index, loop))
    piece = pieces(mesh)
    reach = reaches(points, piece)
    tree = KDTree(len(points))
    for i, point in enumerate(points):
        tree.insert(point, i)
    tree.balance()

    out = np.zeros((len(mesh.loops), 3))
    for i, point in enumerate(points):
        faces, weights = [], []
        for _, j, distance in tree.find_range(point, reach[i]):
            if piece[j] == piece[i]:
                faces += [f for f, _ in around[j]]
                weights += [1.0 - distance / reach[i]] * len(around[j])
        weights = np.array(weights) * areas[faces]
        for face, loop in around[i]:
            total = (weights * likeness(normals[faces] @ normals[face])) @ normals[faces]
            length = np.linalg.norm(total)
            out[loop] = total / length if length > 1e-9 else normals[face]
    return out


def store(mesh):
    """Write the directions into the mesh as its only UV map."""
    found = directions(mesh)
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    layer = mesh.uv_layers.new(name=LAYER)
    layer.data.foreach_set("uv", ((found[:, :2] + 1.0) / 2.0).ravel())


def store_all(objects, slots):
    """Do it for every mesh that uses one of these rock slots."""
    for obj in objects:
        if obj.type == "MESH" and any(m and m.name in slots for m in obj.data.materials):
            store(obj.data)