"""The patterns behind the cloth textures: woven threads, leather grain, hair.

A pattern is a function (x, y) -> (height, brightness). x and y run from 0 to 1
over the picture and every pattern repeats at its edges. Height 0 to 1 becomes
the relief, brightness around 0.5 becomes light and dark spots in the colour.
"""
import math
import random


def _table(seed, count):
    dice = random.Random(seed)
    return [dice.random() for _ in range(count)]


def soft_noise(seed, across, down):
    """Smooth random values, `across` by `down` soft spots in the picture, repeating at the edges."""
    grid = _table(seed, across * down)

    def at(x, y):
        x, y = x * across, y * down
        i, j = math.floor(x), math.floor(y)
        u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        i, j, k, m = i % across, j % down, (i + 1) % across, (j + 1) % down
        top = grid[j * across + i] * (1 - u) + grid[j * across + k] * u
        low = grid[m * across + i] * (1 - u) + grid[m * across + k] * u
        return top * (1 - v) + low * v
    return at


def herringbone(i, j):
    """2 over, 2 under, and the slope turns round every 10 threads."""
    turned = (i // 10) % 2
    return (j + (i if turned else -i - 1)) % 4 < 2


def twill(i, j):
    """2 over, 2 under, always sloping the same way: hard-wearing trouser cloth."""
    return (i + j) % 4 < 2


def plain(i, j):
    """One over, one under: linen and canvas."""
    return (i + j) % 2 == 0


def woven(rule, threads, seed, hairy, uneven, flecks, two_tone):
    """rule(i, j): does the upright thread i lie on top where it meets the level thread j?

    threads: in the picture, each way, a multiple of the rule's repeat. hairy: loose fibres on top.
    uneven: how much the threads change in thickness. flecks: how different the threads are in colour.
    two_tone: how much lighter the upright threads are, which makes the weave show from afar.
    """
    upright, level = _table(seed, threads * 8), _table(seed + 1, threads * 8)
    fibre_up, fibre_level = soft_noise(seed + 2, threads * 5, threads), soft_noise(seed + 3, threads, threads * 5)
    fuzz, swell = soft_noise(seed + 4, 90, 90), soft_noise(seed + 5, threads, 9)
    top = [[rule(i, j) for j in range(threads)] for i in range(threads)]

    def at(x, y):
        wave = (swell(x, y) - 0.5) * uneven
        a, b = x * threads + wave, y * threads + (swell(y, x) - 0.5) * uneven
        i, j = math.floor(a) % threads, math.floor(b) % threads
        u, v = a - math.floor(a), b - math.floor(b)
        over = top[i][j]
        across, along = (u, v) if over else (v, u)
        # Where the thread dives under the next one it sinks.
        before = top[i][j - 1] if over else not top[i - 1][j]
        after = top[i][(j + 1) % threads] if over else not top[(i + 1) % threads][j]
        sink = (0.0 if before else max(0.0, 0.5 - along)) + (0.0 if after else max(0.0, along - 0.5))
        body = math.sqrt(max(0.0, 1 - (2 * across - 1) ** 2)) * (1 - 2.2 * sink * sink)
        fibres = (fibre_up if over else fibre_level)(x, y)
        height = 0.15 + 0.62 * body + 0.13 * (fibres - 0.5) + hairy * (fuzz(x, y) - 0.5)
        tone = (upright[i * 8 + j * 8 // threads] if over else level[j * 8 + i * 8 // threads]) - 0.5
        return height, 0.5 + (two_tone if over else -two_tone) / 2 + flecks * tone + 0.25 * (fibres - 0.5) * hairy
    return at


def leather(cells, seed):
    """Small uneven bumps with fine cracks between them, and duller scuffed places."""
    place = _table(seed, cells * cells * 2)
    soft, scuffs = soft_noise(seed + 1, 7, 7), soft_noise(seed + 2, 60, 60)

    def at(x, y):
        x, y = x + 0.015 * (soft(y, x) - 0.5), y + 0.015 * (soft(x, y) - 0.5)
        a, b = x * cells, y * cells
        i, j = math.floor(a), math.floor(b)
        first = second = 9.0
        for m in (i - 1, i, i + 1):
            for n in (j - 1, j, j + 1):
                k = (n % cells * cells + m % cells) * 2
                far = (m + 0.15 + 0.7 * place[k] - a) ** 2 + (n + 0.15 + 0.7 * place[k + 1] - b) ** 2
                if far < first:
                    first, second = far, first
                elif far < second:
                    second = far
        crack = min(1.0, (math.sqrt(second) - math.sqrt(first)) / 0.35)
        crack = crack * crack * (3 - 2 * crack)
        worn = soft(x, y) * 0.6 + scuffs(x, y) * 0.4
        return 0.35 + 0.45 * crack + 0.15 * (worn - 0.5), 0.40 + 0.35 * (worn - 0.35) + 0.08 * crack
    return at


def hair(seed):
    """Combed strands running down the picture, some lighter than others."""
    wander = soft_noise(seed, 5, 4)
    layers = [(soft_noise(seed + 1, 22, 2), 0.35), (soft_noise(seed + 2, 70, 3), 0.40), (soft_noise(seed + 3, 190, 4), 0.25)]

    def at(x, y):
        x += 0.02 * (wander(x, y) - 0.5)
        value = sum(noise(x, y) * share for noise, share in layers)
        return value, value
    return at


# name: (pattern, strength of the relief, average roughness 0 to 1)
PATTERNS = {
    "cloth_tweed": (woven(herringbone, 40, 11, hairy=0.30, uneven=0.25, flecks=0.35, two_tone=0.34), 5.0, 0.90),
    "cloth_twill": (woven(twill, 40, 23, hairy=0.20, uneven=0.18, flecks=0.24, two_tone=0.16), 5.0, 0.90),
    "cloth_linen": (woven(plain, 48, 37, hairy=0.14, uneven=0.45, flecks=0.11, two_tone=0.0), 4.5, 0.85),
    "leather_worn": (leather(34, 53), 4.0, 0.55),
    "hair_combed": (hair(71), 6.0, 0.60),
}