"""Which bone moves which part of a person, and how softly the joints bend.

One rule per garment, by position in the rest pose. Blender's automatic
weights get confused by clothes lying on each other; these rules give the
same height on the jacket, waistcoat and shirt the same bones, so the layers
move together and don't cut through each other.
All heights are measured from the person's own joints, so the rules fit other
sizes too. Every rule is a function (point, joints) -> {bone: weight}.
"""
from mathutils import Vector


class Joints:
    """Where the joints of a skeleton are, read once from its rest pose."""

    def __init__(self, rig):
        self.at = {b.name: b.head_local.copy() for b in rig.data.bones}
        self.end = {b.name: b.tail_local.copy() for b in rig.data.bones}

    def z(self, bone):
        return self.at[bone].z


def ease(x, low, high):
    """0 below low, 1 above high, a soft step between."""
    t = min(1.0, max(0.0, (x - low) / (high - low)))
    return t * t * (3 - 2 * t)


def mix(first, second, share):
    out = {b: w * (1 - share) for b, w in first.items()}
    for b, w in second.items():
        out[b] = out.get(b, 0.0) + w * share
    return out


def torso(co, j):
    """Pelvis and spine by height."""
    out = {"pelvis": 1.0}
    for name in ("spine_01", "spine_02", "spine_03"):
        z = j.z(name)
        out = mix(out, {name: 1.0}, ease(co.z, z - 0.05, z + 0.05))
    return out


def chain(co, points, names, soft):
    """Along a chain of joints: the bone at that spot, blended over `soft` metres at each joint."""
    out = {names[0]: 1.0}
    for k in range(1, len(names)):
        axis = (points[k + 1] - points[k - 1]).normalized()
        out = mix(out, {names[k]: 1.0}, ease((co - points[k]).dot(axis), -soft, soft))
    return out


def upper_body(co, j):
    s, x = ("l" if co.x > 0 else "r"), abs(co.x)
    arm_x, arm_z = abs(j.at[f"upperarm_{s}"].x), j.z(f"upperarm_{s}")
    out = torso(co, j)
    high = ease(co.z, arm_z - 0.108, arm_z + 0.012)
    out = mix(out, {f"clavicle_{s}": 1.0}, 0.8 * high * ease(x, arm_x - 0.106, arm_x - 0.016))
    share = 0.45 * ease(co.z, arm_z - 0.168, arm_z - 0.028) * ease(x, arm_x - 0.016, arm_x + 0.039)
    return mix(out, {f"upperarm_{s}": 1.0}, share)


def jacket(co, j):
    s, waist = ("l" if co.x > 0 else "r"), j.z("pelvis")
    tail = ease(waist - co.z, 0.0, 0.20) * ease(abs(co.x), 0.01, 0.10)
    return mix(upper_body(co, j), {f"thigh_{s}": 1.0}, 0.45 * tail)           # the skirts follow the legs a little


def strap(co, j):
    """Lies on the jacket. Its ends hang on the thing it carries, a bone called can."""
    near = (co - j.at["can"]).length
    return mix(jacket(co, j), {"can": 1.0}, 1.0 - ease(near, 0.09, 0.24))


def sleeve(co, j, s):
    names = [f"clavicle_{s}", f"upperarm_{s}", f"lowerarm_{s}"]
    return chain(co, [j.at[n] for n in names] + [j.end[names[-1]]], names, 0.055)


def trousers(co, j):
    left = ease(co.x, -0.025, 0.025)
    legs = {}
    for s, share in (("l", left), ("r", 1 - left)):
        if share > 0:
            knee = ease(j.z(f"calf_{s}") - co.z, -0.065, 0.065)
            legs[f"thigh_{s}"], legs[f"calf_{s}"] = share * (1 - knee), share * knee
    # The front of the hip gives way earlier than the seat.
    front, down = co.y < 0, j.z("pelvis") - co.z
    return mix({"pelvis": 1.0}, legs, ease(down, -0.02 if front else 0.01, 0.14 if front else 0.20))


def boots(co, j):
    s = "l" if co.x > 0 else "r"
    ankle, ball = j.z(f"foot_{s}"), j.at[f"ball_{s}"].y
    out = mix({f"foot_{s}": 1.0}, {f"ball_{s}": 1.0}, ease(ball - co.y, -0.0196, 0.0204))
    return mix(out, {f"calf_{s}": 1.0}, ease(co.z, ankle, ankle + 0.05))


def hand(co, j, s):
    wrist, down = j.at[f"hand_{s}"], j.end[f"hand_{s}"]
    along = (down - wrist).normalized()
    palm = mix({f"lowerarm_{s}": 1.0}, {f"hand_{s}": 1.0}, ease((co - wrist).dot(along), -0.022, 0.016))
    best = None
    for finger in ("index", "middle", "ring", "pinky", "thumb"):
        names = [f"{finger}_0{k}_{s}" for k in (1, 2, 3)]
        points = [j.at[n] for n in names] + [j.end[names[-1]]]
        near = min(_distance(co, p, q) for p, q in zip(points, points[1:]))
        near /= 1.25 if finger == "thumb" else 1.0
        if best is None or near < best[0]:
            best = near, names, points
    _, names, points = best
    soft = 0.007
    finger = chain(co, points, names, soft)
    start = (points[1] - points[0]).normalized()
    wide = 0.016 if names[0].startswith("thumb") else 0.009
    return mix(palm, finger, ease((co - points[0]).dot(start), -wide, wide * 0.8))


def _distance(p, a, b):
    ab = b - a
    t = min(1.0, max(0.0, (p - a).dot(ab) / ab.length_squared))
    return (p - a - ab * t).length


def head(co, j):
    top = j.z("head")
    return mix({"neck_01": 1.0}, {"head": 1.0}, ease(co.z, top - 0.065, top))


def neck(co, j):
    low = j.z("neck_01")
    return mix({"spine_03": 1.0}, {"neck_01": 1.0}, ease(co.z, low - 0.05, low + 0.03))


RULES = {
    "Head": head, "Neck": neck,
    "Hair": lambda co, j: {"head": 1.0},
    "Hat": lambda co, j: {"hat": 1.0},                    # needs a bone called hat, see skeleton.py
    "Shirt": upper_body, "Waistcoat": upper_body, "Jacket": jacket, "Trousers": trousers, "Boots": boots,
    "Belt": trousers, "Strap": strap,                     # a strap needs a bone called can, see guide.py
    "Holster": lambda co, j: {"holster": 1.0},            # and a holster one called holster
    "Sleeve_L": lambda co, j: sleeve(co, j, "l"), "Sleeve_R": lambda co, j: sleeve(co, j, "r"),
    "Hand_L": lambda co, j: hand(co, j, "l"), "Hand_R": lambda co, j: hand(co, j, "r"),
}

def softened(obj, weights, rounds):
    """Every point takes over some of its neighbours' bones, so a tightly closed fist gets no dents."""
    near = [[] for _ in weights]
    for a, b in obj.data.edge_keys:
        near[a].append(b)
        near[b].append(a)
    for _ in range(rounds):
        out = []
        for own, others in zip(weights, near):
            around = {}
            for k in others:
                for bone, w in weights[k].items():
                    around[bone] = around.get(bone, 0.0) + w / len(others)
            out.append(mix(own, around, 0.5))
        weights = out
    return weights


def attach(obj, part, rig):
    """Give every vertex its bones (at most 4, adding up to 1) and hang the mesh on the rig."""
    groups, joints = {}, Joints(rig)
    weights = [RULES[part](Vector(v.co), joints) for v in obj.data.vertices]
    if part.startswith("Hand"):
        weights = softened(obj, weights, 10)
    for v, bones in zip(obj.data.vertices, weights):
        found = sorted(bones.items(), key=lambda bw: -bw[1])[:4]
        total = sum(w for _, w in found)
        for bone, w in found:
            if w / total > 0.001:
                if bone not in groups:
                    groups[bone] = obj.vertex_groups.new(name=bone)
                groups[bone].add([v.index], w / total, "REPLACE")