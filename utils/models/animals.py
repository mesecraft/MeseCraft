#!/usr/bin/env python3
"""Build MeseCraft's animals and monsters: models and textures in one go.

These replace models that recreated Minecraft's mobs. The shapes here were
planned from the real animals (or from scratch, for the monsters), so keep it
that way: don't copy another game's box sizes when you edit them.

Each function returns a Model (see boxmodel.py). Mobs that come in several
colours take a scheme, and all their textures share one model. All models face
+Z and stand on y = 0. Small mobs are built larger than life for the detail,
and shrunk by `visual_size` in their Lua file.

Original art for MeseCraft (AGPLv3, like the rest of the game).

Usage: python3 animals.py GAME_DIR            write the models and textures
       python3 animals.py GAME_DIR sheet.png  also draw a picture of them all
"""
import math
import os
import sys

from PIL import Image, ImageDraw

from boxmodel import Model, rot, qmul
from mobs import MOBS, grain, h01, mix, shade, wave

BLACK = (24, 22, 24)
WHITE = (240, 238, 230)

# Every mob uses the same frame ranges, so the Lua side is the same too.
STAND, WALK, RUN = (0, 80), (90, 130), (140, 160)
DIE, ATTACK = (170, 190), (200, 220)


# --------------------------------------------------------------------------
# Helpers

def new_model(tex_size, die=False, attack=False):
    m = Model(tex_size)
    m.anim("stand", *STAND)
    m.anim("walk", *WALK)
    m.anim("run", *RUN)
    if die:
        m.anim("die", *DIE)
    if attack:
        m.anim("attack", *ATTACK)
    return m


def pair(m, bones, lo, hi, paint):
    """The same box on both sides. `bones` is one bone, or a (left, right) pair."""
    left, right = bones if isinstance(bones, tuple) else (bones, bones)
    m.box(left, lo, hi, paint)
    m.box(right, (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]), paint)


def coat(base, back=None, belly=None, top=99, bottom=-99, seed="coat", amount=0.05, extra=None):
    """Fur or skin: darker along the back, paler underneath, with some grain.

    `extra(p, n)` can return a colour for markings, or None for the plain coat.
    """
    def paint(p, n):
        c = extra(p, n) if extra else None
        if c is None:
            c = base
            if back:
                c = mix(c, back, (p[1] - top) / 2)
            if belly and (p[1] < bottom or n[1] < 0):
                c = belly
        return shade(c, grain(p, seed, amount) * grain(p, seed + "2", amount * 0.8, 2))
    return paint


def plain(colour, seed="plain", amount=0.05):
    return coat(colour, seed=seed, amount=amount)


def plate(m, bone, lo, hi, shape, paint):
    """A thin part with a stepped outline: a fin, a wing, an ear.

    The box from `lo` to `hi` is cut into one-pixel columns across its two long
    sides. Those whose centre passes `shape` are joined into as few boxes as
    is easy, so the outline has solid edges from every angle.
    """
    thin = min(range(3), key=lambda k: hi[k] - lo[k])
    u, v = (k for k in range(3) if k != thin)

    def steps(axis):
        count = math.ceil(hi[axis] - lo[axis] - 1e-6)
        return [(lo[axis] + k, min(lo[axis] + k + 1, hi[axis])) for k in range(count)]

    def inside(a, b):
        p = [(lo[k] + hi[k]) / 2 for k in range(3)]
        p[u], p[v] = sum(a) / 2, sum(b) / 2
        return shape(p)

    blocks = []  # [u from, u to, v from, v to]
    for b in steps(v):
        runs = []
        for a in steps(u):
            if inside(a, b):
                if runs and runs[-1][1] == a[0]:
                    runs[-1][1] = a[1]
                else:
                    runs.append([a[0], a[1]])
        for run in runs:
            same = [k for k in blocks if k[:2] == run and k[3] == b[0]]
            if same:
                same[0][3] = b[1]
            else:
                blocks.append(run + list(b))
    for u0, u1, v0, v1 in blocks:
        low, high = list(lo), list(hi)
        low[u], high[u], low[v], high[v] = u0, u1, v0, v1
        m.box(bone, tuple(low), tuple(high), paint)


def plates(m, bone, lo, hi, shape, paint):
    """The same plate on both sides."""
    plate(m, bone, lo, hi, shape, paint)
    plate(m, bone, (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2]), shape, paint)


def eye_at(n, p, y, z, white=None):
    """An eye on the side of a head: dark, with an optional pale texel behind it."""
    if abs(n[0]) < 0.5 or not y <= p[1] < y + 1:
        return None
    if z < p[2] < z + 1:
        return BLACK
    if white and z - 1 < p[2] < z:
        return white
    return None


def swing(bone, name, axis, angle, cycles=1, phase=0.0):
    bone.motion[name] = lambda t: rot(axis, angle * wave(t, cycles, phase))


def four_legs(m, body, joints, walk=24, run=36):
    """Leg bones for (name, x, y, z) joints, with walk and gallop swings."""
    legs = {}
    for name, x, y, z in joints:
        leg = legs[name] = m.bone(name, (x, y, z), body)
        swing(leg, "walk", "x", walk, 1, 0.0 if name in ("fl", "br") else 0.5)
        swing(leg, "run", "x", run, 1, 0.0 if name[0] == "f" else 0.45)
    return legs


# --------------------------------------------------------------------------
# Fish. They swim by bending the tail stalk, then the tail fin, a beat behind.

def fish_bones(m, y, stalk_z, fin_z):
    body = m.bone("body", (0, y, 0))
    stalk = m.bone("stalk", (0, y, stalk_z), body)
    fin = m.bone("tail", (0, y, fin_z), stalk)
    for name, angle in (("stand", 8), ("walk", 14), ("run", 22)):
        cycles = 2 if name != "run" else 1
        swing(body, name, "y", angle * 0.3, cycles, 0.5)
        swing(stalk, name, "y", angle, cycles)
        swing(fin, name, "y", angle * 1.2, cycles, -0.15)
    # Dying: roll belly up.
    body.motion["die"] = lambda t: rot("z", 170 * min(1.0, t * 1.3))
    return body, stalk, fin


def side_fins(m, body, x, y, z, length, height, paint):
    """Pectoral fins that stand off the body and paddle."""
    for side in (1, -1):
        b = m.bone("fin%d" % side, (side * x, y, z), body, rot("y", side * -28))
        lo, hi = (x, y - height, z - length), (x + 1, y, z)
        if side < 0:
            lo, hi = (-hi[0], lo[1], lo[2]), (-lo[0], hi[1], hi[2])
        m.box(b, lo, hi, paint)
        swing(b, "stand", "y", side * 14, 3)
        swing(b, "walk", "y", side * 14, 3)


def salmon():
    """A sockeye in its spawning colours: red body, green head, hooked jaw."""
    m = new_model((64, 64), die=True)
    body, stalk, tail = fish_bones(m, 5, -5, -10)
    red, green = (190, 48, 40), (76, 98, 66)

    def skin(p, n):
        x, y, z = p
        edge = 6 + 0.35 * (y - 5)
        if z > edge:
            return eye_at(n, p, 6, 8) or shade(mix(green, (170, 178, 150), (4 - y) / 2), grain(p, "salmon", 0.05))
        c = mix(red, (120, 30, 34), (y - 7) / 2)
        c = mix(c, (222, 120, 96), (3.4 - y) / 2)
        if y > 6 and h01("spot", math.floor(x), math.floor(y), math.floor(z)) < 0.14:
            c = (74, 26, 30)
        return shade(c, grain(p, "salmon", 0.05))

    fin = plain((128, 44, 40), "fin", 0.08)
    m.box(body, (-2, 2, -5), (2, 8, 5), skin)
    m.box(body, (-1.5, 7, -3), (1.5, 9, 4), skin)  # the hump of a spawning male
    m.box(body, (-1.5, 2.5, 5), (1.5, 7.5, 9), skin)
    m.box(body, (-1, 4, 9), (1, 6, 12), skin)
    m.box(body, (-0.5, 3, 11), (0.5, 4, 13), plain((150, 154, 128), "jaw"))
    plate(m, body, (-0.5, 9, -3), (0.5, 12, 2), lambda p: p[1] < 11.4 + (p[2] - 1) * 0.5, fin)
    plate(m, body, (-0.5, 0, -1), (0.5, 2, 2), lambda p: p[1] > (1 - p[2]) * 0.6, fin)
    m.box(stalk, (-1.5, 2.5, -10), (1.5, 7.5, -5), skin)
    m.box(stalk, (-0.5, 7.5, -9), (0.5, 9.5, -7), fin)
    plate(m, stalk, (-0.5, 0.5, -9), (0.5, 2.5, -6), lambda p: p[1] > 1 or p[2] < -7, fin)
    plate(m, tail, (-0.5, 1, -15), (0.5, 9, -9), lambda p: abs(p[1] - 5) < 1 + (-9 - p[2]) * 0.8 and abs(p[1] - 5) > (-12.6 - p[2]) * 1.4, fin)
    side_fins(m, body, 2, 4, 5, 3, 2, fin)
    return m


def cod():
    """An Atlantic cod: olive and freckled, three back fins and a chin barbel."""
    m = new_model((64, 64), die=True)
    body, stalk, tail = fish_bones(m, 5, -4, -10)
    olive, cream = (126, 116, 74), (222, 212, 184)

    def skin(p, n):
        x, y, z = p
        eye = eye_at(n, p, 5, 9, (210, 190, 110))
        if eye:
            return eye
        if abs(n[0]) and abs(y - (5.5 + max(0, z) * 0.12)) < 0.5 and z < 6:
            return shade(cream, 0.96)  # the pale line along its side
        c = mix(olive, (92, 84, 54), (y - 6.5) / 2)
        c = mix(c, cream, (4.6 - y) / 2)
        if y > 4 and h01("freckle", math.floor(x), math.floor(y), math.floor(z)) < 0.3:
            c = shade(c, 0.8)
        return shade(c, grain(p, "cod", 0.05))

    fin = plain((112, 102, 68), "fin", 0.08)
    m.box(body, (-2.5, 2, -4), (2.5, 7, 6), skin)
    m.box(body, (-2, 2.5, 6), (2, 6.5, 11), skin)
    m.box(body, (-1.5, 3.5, 11), (1.5, 5.5, 13), skin)
    m.box(body, (-0.5, 1.5, 10), (0.5, 2.5, 11), plain(cream, "barbel"))
    plate(m, body, (-0.5, 7, 1), (0.5, 10, 5), lambda p: p[1] - 7 < 0.7 + (5 - p[2]) * 0.9 and p[1] < 7.6 + (p[2] + 1), fin)
    plate(m, body, (-0.5, 7, -4), (0.5, 9, 0), lambda p: p[1] < 9.2 + (p[2] + 1) * 0.4, fin)
    plate(m, body, (-0.5, 0, -3), (0.5, 2, 2), lambda p: p[1] > 0.6 + (p[2] < -1.5), fin)
    m.box(stalk, (-1.5, 3, -10), (1.5, 6, -4), skin)
    plate(m, stalk, (-0.5, 6, -9), (0.5, 8, -5), lambda p: p[1] < 8.4 + (p[2] + 5) * 0.4, fin)
    plate(m, stalk, (-0.5, 1, -9), (0.5, 3, -5), lambda p: p[1] > 0.8 - (p[2] + 5) * 0.4, fin)
    plate(m, tail, (-0.5, 2, -13), (0.5, 7, -9), lambda p: abs(p[1] - 4.5) < 1.2 + (-9 - p[2]) * 0.6, fin)
    side_fins(m, body, 2.5, 4, 5, 4, 2, fin)
    return m


# One scheme per texture, after real snappers.
SNAPPERS = [
    dict(back=(178, 40, 36), body=(214, 74, 62), belly=(240, 176, 158), fin=(196, 52, 44)),  # red snapper
    dict(back=(92, 116, 166), body=(170, 176, 200), belly=(236, 228, 232), fin=(238, 200, 48),
         line=(242, 206, 52)),  # yellowtail
    dict(back=(226, 178, 40), body=(244, 204, 58), belly=(246, 236, 206), fin=(240, 196, 44),
         stripes=(84, 150, 216)),  # bluestripe
    dict(back=(92, 84, 76), body=(136, 122, 108), belly=(204, 190, 172), fin=(100, 84, 78), mask=(64, 56, 54)),  # mangrove
    dict(back=(170, 52, 48), body=(238, 226, 218), belly=(246, 240, 234), fin=(150, 40, 42), bars=(152, 40, 42)),  # emperor
    dict(back=(44, 40, 46), body=(70, 62, 70), belly=(134, 122, 126), fin=(36, 32, 38), spots=(240, 240, 236)),  # midnight
]


def snapper(s):
    m = new_model((64, 64), die=True)
    body, stalk, tail = fish_bones(m, 6, -4, -7)

    def skin(p, n):
        x, y, z = p
        eye = eye_at(n, p, 7, 6, WHITE)
        if eye:
            return eye
        c = mix(s["body"], s["back"], (y - 8) / 2.5)
        c = mix(c, s["belly"], (4 - y) / 2)
        if s.get("line") and abs(y - 7) < 0.6:
            c = s["line"]
        if s.get("stripes") and y > 4 and math.floor(y) % 2 == 0:
            c = s["stripes"]
        if s.get("bars") and (4 < z + (y - 6) * 0.3 < 6 or -1.5 < z - (y - 6) * 0.3 < 0.6 or z < -4.5):
            c = s["bars"]
        if s.get("mask") and z > 4 and abs((y - 6) - (z - 5)) < 0.8:
            c = s["mask"]
        if s.get("spots") and y > 8 and (abs(z + 2) < 1 or abs(z - 3) < 1) and y < 10:
            c = s["spots"]
        return shade(c, grain(p, "snapper", 0.05))

    fin = plain(s["fin"], "fin", 0.07)
    spiny = lambda p: p[1] < 13.6 - abs(p[2] - 1) * 0.35 - (math.floor(p[2]) % 2) * 0.9
    m.box(body, (-1.5, 2, -4), (1.5, 11, 4), skin)
    m.box(body, (-1, 3, 4), (1, 9, 7), skin)
    m.box(body, (-1, 3.5, 7), (1, 6.5, 9), skin)
    plate(m, body, (-0.5, 11, -4), (0.5, 14, 4), spiny, fin)
    plate(m, body, (-0.5, 0, -4), (0.5, 2, -1), lambda p: p[1] > 0.5 or p[2] < -2, fin)
    m.box(body, (-0.5, 0, 1), (0.5, 2, 3), fin)
    m.box(stalk, (-1, 4, -8), (1, 8, -4), skin)
    plate(m, tail, (-0.5, 2, -12), (0.5, 10, -8), lambda p: abs(p[1] - 6) < 1.6 + (-8 - p[2]) and abs(p[1] - 6) > (-10 - p[2]) * 1.2, fin)
    side_fins(m, body, 1.5, 5.5, 4, 3, 2, fin)
    return m


def dolphin():
    """A bottlenose dolphin. Unlike the fish, its tail beats up and down."""
    m = new_model((128, 64))
    grey, dark, pale = (112, 128, 146), (78, 92, 112), (214, 220, 224)
    body = m.bone("body", (0, 8, 0))
    head = m.bone("head", (0, 8, 8), body)
    stock = m.bone("stock", (0, 8, -6), body)
    tip = m.bone("tip", (0, 8, -13), stock)

    def skin(p, n):
        x, y, z = p
        eye = eye_at(n, p, 7, 11)
        if eye:
            return eye
        c = mix(grey, dark, (y - 9 + 0.12 * z) / 2)
        c = mix(c, pale, (6.6 - y + 0.06 * z) / 1.5)
        return shade(c, grain(p, "dolphin", 0.03) * grain(p, "dolphin2", 0.03, 3))

    fin = plain(dark, "fin", 0.04)
    m.box(body, (-3.5, 4, -6), (3.5, 12, 5), skin)
    m.box(body, (-3, 4.5, 5), (3, 11.5, 9), skin)
    m.box(head, (-2.5, 5, 9), (2.5, 11, 13), skin)
    m.box(head, (-1.5, 5.5, 13), (1.5, 7.5, 17), skin)
    m.box(stock, (-2.5, 5, -10), (2.5, 11, -6), skin)
    m.box(stock, (-1.5, 6, -15), (1.5, 10, -10), skin)
    plate(m, tip, (-7, 7.5, -20), (7, 8.5, -15), lambda p: abs(p[0]) < 7.4 - (-15 - p[2] - 2.5) ** 2 * 0.5 and -p[2] < 19.6 - max(0, 1.5 - abs(p[0])) and
              -p[2] > 14.5 + abs(p[0]) * 0.45, fin)
    plate(m, body, (-0.5, 12, -5), (0.5, 16, 1), lambda p: p[2] < 1.2 - (p[1] - 12) * 1.2 and p[2] > -3.6 - (p[1] - 12) * 0.4, fin)
    for side in (1, -1):
        b = m.bone("flipper%d" % side, (side * 3, 5, 5), body, qmul(rot("z", side * -30), rot("y", side * 25)))
        lo, hi = (3, 4.5, 2), (9, 5.5, 5)
        if side < 0:
            lo, hi = (-9, 4.5, 2), (-3, 5.5, 5)
        plate(m, b, lo, hi, lambda p: 5 - p[2] > (abs(p[0]) - 3) * 0.32, fin)
        for name, angle in (("stand", 6), ("walk", 10), ("run", 6)):
            swing(b, name, "z", side * angle)
    for name, angle in (("stand", 4), ("walk", 9), ("run", 15)):
        swing(body, name, "x", angle * 0.35, 1, 0.5)
        swing(head, name, "x", angle * 0.4)
        swing(stock, name, "x", angle)
        swing(tip, name, "x", angle * 1.6, 1, -0.15)
    return m


def turtle():
    """A green sea turtle with a domed, tiled shell and long front flippers."""
    m = new_model((128, 64))
    skin_c, shell_c, seam = (112, 134, 84), (96, 82, 48), (58, 50, 34)
    body = m.bone("body", (0, 4, 0))
    head = m.bone("head", (0, 4.5, 9), body)

    def shell(p, n):
        x, y, z = p
        row = math.floor((z + 100) / 4)
        col = math.floor((x + 100 + (row % 2) * 2) / 4)
        edge = (z + 100) % 4 < 1 or (x + 100 + (row % 2) * 2) % 4 < 1
        c = seam if edge else mix(shell_c, (142, 118, 62), h01("scute", row, col))
        if not edge and h01("ray", math.floor(x), math.floor(z)) < 0.25:
            c = shade(c, 1.2)
        return shade(c, grain(p, "shell", 0.05))

    def scales(p, n):
        c = skin_c if h01("scale", *(math.floor(k) for k in p)) < 0.62 else (74, 92, 60)
        return eye_at(n, p, 5, 12) or shade(c, grain(p, "scales", 0.05))

    def rounded(rx, rz, cz):
        return lambda p: (abs(p[0]) / rx) ** 3 + (abs(p[2] - cz) / rz) ** 3 < 1.05

    plate(m, body, (-7, 3, -8), (7, 5, 9), rounded(7.2, 8.7, 0.5), shell)
    m.box(body, (-6, 5, -7), (6, 7, 7), shell)
    m.box(body, (-4, 7, -5), (4, 8, 5), shell)
    m.box(body, (-5, 2, -6), (5, 3, 7), plain((214, 200, 146), "plastron"))
    m.box(head, (-1.5, 3, 8), (1.5, 5, 10), scales)
    m.box(head, (-2, 3, 10), (2, 7, 14), scales)
    m.box(head, (-1.5, 3.5, 14), (1.5, 5.5, 15), plain((150, 144, 96), "beak"))
    m.box(body, (-0.5, 3, -11), (0.5, 4, -8), scales)
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side > 0 else (-b, -a)

        front = m.bone("front%d" % side, (side * 6, 4, 6), body, rot("y", side * 24))
        x0, x1 = span(6, 17)
        plate(m, front, (x0, 3, 3), (x1, 4, 8), lambda p: p[2] < 8.4 - max(0, abs(p[0]) - 10) * 0.5 and p[2] > 3 + (abs(p[0]) < 8) * 1 + (abs(p[0]) > 16), scales)
        rear = m.bone("rear%d" % side, (side * 4, 4, -7), body, rot("y", side * 40))
        x0, x1 = span(4, 10)
        plate(m, rear, (x0, 3, -9), (x1, 4, -5), lambda p: abs(p[2] + 7) < 1 + (abs(p[0]) - 4) * 0.4 and
                                                abs(p[0]) + abs(p[2] + 7) < 11, scales)
        for name, angle in (("stand", 6), ("walk", 26), ("run", 34)):
            swing(front, name, "z", side * angle)
            swing(rear, name, "y", side * angle * 0.4, 1, 0.25)
    for name in ("stand", "walk", "run"):
        swing(head, name, "x", 5, 1, 0.3)
    return m


# --------------------------------------------------------------------------
# Farm animals

def cow(s):
    """A pale, patched cow with horns."""
    m = new_model((128, 64))
    body = m.bone("body", (0, 15, 0))
    neck = m.bone("neck", (0, 18, 8), body)
    head = m.bone("head", (0, 21, 11), neck)
    tail = m.bone("tail", (0, 19, -9), body, rot("x", 6))

    def patches(p, n):
        # Large soft-edged patches: a few circles fixed on the body.
        for cx, cy, cz, r in ((4, 17, 4, 4.4), (-5, 14, -3, 4.8), (3, 19, -7, 3.6), (-3, 20, 6, 3.2)):
            if math.dist(p, (cx, cy, cz)) + h01("edge", *(math.floor(k) for k in p)) < r:
                return s["patch"]
        return None

    hide = coat(s["coat"], s["back"], s["belly"], 18, 9.5, "cow", 0.05, patches)

    def face(p, n):
        x, y, z = p
        eye = eye_at(n, p, 22, 14, WHITE)
        if eye:
            return eye
        if n[2] > 0 and abs(x) < 1 or n[1] > 0 and abs(x) < 1:
            return shade(s["blaze"], grain(p, "blaze", 0.03))
        return shade(s["coat"], grain(p, "face", 0.05))

    def muzzle(p, n):
        if n[2] > 0 and 19 < p[1] < 20 and 1 < abs(p[0]) < 2:
            return (92, 60, 58)  # nostrils
        return shade((214, 170, 156), grain(p, "muzzle", 0.04))

    def leg(p, n):
        if p[1] < 1.5:
            return shade((62, 52, 46), grain(p, "hoof", 0.08))
        return shade(s["sock"] if p[1] < 5 else s["coat"], grain(p, "leg", 0.05))

    horn = lambda p, n: shade(mix((226, 214, 186), (84, 72, 62), (p[1] - 25) / 1.6), grain(p, "horn", 0.05))
    m.box(body, (-5.5, 9, -9), (5.5, 20, 8), hide)
    m.box(body, (-4, 20, 2), (4, 21, 8), hide)  # withers
    m.box(body, (-2.5, 7.5, -7), (2.5, 9, -3), plain((226, 168, 160), "udder"))
    m.box(neck, (-2.5, 14, 7), (2.5, 22, 12), hide)
    m.box(head, (-3, 18, 10), (3, 25, 16), face)
    m.box(head, (-2.5, 17.5, 16), (2.5, 21.5, 19), muzzle)
    pair(m, head, (3, 22, 11), (6, 24, 12), plain(s["back"], "ear"))
    pair(m, head, (2, 25, 12), (4, 26, 13), horn)
    pair(m, head, (4, 25, 12), (5, 28, 13), horn)
    m.box(tail, (-0.5, 10, -10), (0.5, 19, -9), hide)
    m.box(tail, (-1, 7, -10.5), (1, 10, -8.5), plain(s["tuft"], "tuft"))
    for name, bone in four_legs(m, body, (("fl", 3.5, 10, 6), ("fr", -3.5, 10, 6), ("bl", 3.5, 10, -7), ("br", -3.5, 10, -7)), 20, 32).items():
        x, z = bone.pivot[0], bone.pivot[2]
        m.box(bone, (x - 1.5, 0, z - 1.5), (x + 1.5, 10, z + 1.5), leg)
    head.motion["stand"] = lambda t: qmul(rot("y", 9 * wave(t)), rot("x", 3 * wave(t, 2)))
    swing(tail, "stand", "z", 16, 2)
    swing(neck, "walk", "x", 4, 2)
    swing(tail, "walk", "z", 8)
    swing(neck, "run", "x", 7, 1)
    return m


COW = dict(coat=(226, 220, 208), patch=(86, 58, 42), back=(214, 206, 192), belly=(222, 206, 192), blaze=(238, 232, 222),
           sock=(232, 226, 214), tuft=(70, 50, 38))


def pig():
    """A barrel-shaped pig with floppy ears and a curly tail."""
    m = new_model((64, 64))
    pink, rosy = (234, 164, 156), (212, 128, 124)
    body = m.bone("body", (0, 9, 0))
    head = m.bone("head", (0, 10, 7), body)
    tail = m.bone("tail", (0, 11, -8), body)

    def mud(p, n):
        if p[1] < 6.5 and h01("mud", *(math.floor(k) for k in p)) < 0.4:
            return (150, 108, 86)
        if math.dist(p, (4, 13, -4)) < 3 + h01("s", *(math.floor(k) for k in p)):
            return (108, 84, 82)
        return None

    hide = coat(pink, (222, 146, 140), (240, 184, 174), 13, 5.6, "pig", 0.04, mud)

    def face(p, n):
        return eye_at(n, p, 10, 11, WHITE) or shade(pink, grain(p, "face", 0.04))

    def snout(p, n):
        if n[2] > 0 and 0.5 < abs(p[0]) < 1.5 and 8 < p[1] < 9.5:
            return (128, 66, 68)
        return shade(rosy, grain(p, "snout", 0.04))

    m.box(body, (-4.5, 5, -7), (4.5, 14, 6), hide)
    m.box(body, (-3.5, 6, -8), (3.5, 13, -7), hide)
    m.box(body, (-3.5, 6, 6), (3.5, 13, 8), hide)
    m.box(head, (-3, 6, 7), (3, 12, 13), face)
    m.box(head, (-2, 7, 13), (2, 10, 15), snout)
    pair(m, head, (1.5, 11, 11), (4.5, 13, 12), plain(rosy, "ear"))
    pair(m, head, (3.5, 9, 11), (4.5, 11, 12), plain(rosy, "ear"))
    m.box(tail, (-0.5, 10.5, -10), (0.5, 11.5, -8), plain(rosy, "tail"))
    m.box(tail, (-0.5, 11.5, -10), (1.5, 12.5, -9), plain(rosy, "tail"))
    for bone in four_legs(m, body, (("fl", 2.75, 6, 4), ("fr", -2.75, 6, 4), ("bl", 2.75, 6, -5), ("br", -2.75, 6, -5)), 24, 38).values():
        x, z = bone.pivot[0], bone.pivot[2]
        m.box(bone, (x - 1.5, 0, z - 1.5), (x + 1.5, 6, z + 1.5),
              lambda p, n: shade((112, 78, 74) if p[1] < 1 else pink, grain(p, "leg", 0.05)))
    head.motion["stand"] = lambda t: rot("x", 6 + 8 * wave(t, 2))  # rooting around
    swing(tail, "stand", "z", 25, 3)
    swing(head, "walk", "x", 4, 2)
    swing(tail, "walk", "z", 20, 2)
    swing(body, "run", "x", 4, 1, 0.25)
    return m


def sheep(shorn=False):
    """A black-faced sheep. The shorn texture leaves the wool boxes transparent."""
    m = new_model((128, 64))
    dark = (54, 48, 48)
    body = m.bone("body", (0, 12, 0))
    head = m.bone("head", (0, 16, 8), body)

    def wool(p, n):
        if shorn:
            return None
        curl = 0.93 if (math.floor(p[0]) + 2 * math.floor(p[1]) + math.floor(p[2])) % 3 == 0 else 1.02
        return shade((232, 226, 210), curl * grain(p, "wool", 0.05))

    def face(p, n):
        if n[2] > 0 and p[1] < 14 and abs(p[0]) < 1:
            return (96, 78, 78)
        return eye_at(n, p, 16, 11, (214, 196, 120)) or shade(dark, grain(p, "face", 0.08))

    leg = plain(dark, "leg", 0.08)
    m.box(body, (-3.5, 8, -7), (3.5, 16, 6), plain((226, 196, 180), "skin", 0.03))
    m.box(body, (-5.5, 7, -9), (5.5, 18, 7), wool)
    m.box(body, (-4, 18, -7), (4, 19, 5), wool)
    m.box(body, (-3.5, 9, 7), (3.5, 17, 9), wool)
    m.box(head, (-2, 12, 8), (2, 18, 13), face)
    m.box(head, (-1.5, 12, 13), (1.5, 15, 15), face)
    m.box(head, (-2.5, 17, 8), (2.5, 20, 12), wool)
    pair(m, head, (2, 15.5, 9), (5, 16.5, 11), leg)
    m.box(body, (-1, 9, -11), (1, 15, -9), wool)
    for bone in four_legs(m, body, (("fl", 2.5, 8, 4), ("fr", -2.5, 8, 4), ("bl", 2.5, 8, -5), ("br", -2.5, 8, -5)), 22, 34).values():
        x, z = bone.pivot[0], bone.pivot[2]
        m.box(bone, (x - 1, 0, z - 1), (x + 1, 9, z + 1), leg)
        m.box(bone, (x - 2, 5, z - 2), (x + 2, 8, z + 2), wool)
    # Standing: put the head down to graze, chew, and look up again.
    head.motion["stand"] = lambda t: rot("x", 42 * max(0.0, math.sin(math.pi * t)) ** 0.5 + 3 * wave(t, 8))
    swing(head, "walk", "x", 5, 2)
    swing(body, "run", "x", 4, 1, 0.25)
    return m


def chicken():
    """A russet hen with a tall tail, red comb and wattles."""
    m = new_model((64, 64))
    russet, gold, red = (164, 82, 40), (214, 142, 66), (206, 38, 34)
    body = m.bone("body", (0, 8, 0))
    neck = m.bone("neck", (0, 10, 3), body)
    tail = m.bone("tail", (0, 10, -4), body, rot("x", 30))

    def feathers(p, n):
        c = mix(russet, (120, 54, 30), (p[1] - 10) / 2)
        if (math.floor(p[1]) + math.floor(p[2])) % 3 == 0:
            c = shade(c, 0.84)
        return shade(c, grain(p, "feather", 0.06))

    ruff = lambda p, n: shade(mix(gold, russet, (11 - p[1]) / 4), grain(p, "ruff", 0.07))
    head_p = lambda p, n: eye_at(n, p, 15, 6) or (red if abs(n[0]) and p[1] < 15 and p[2] > 6 else shade(gold, grain(p, "head", 0.05)))
    dark_tail = lambda p, n: shade(mix((52, 62, 54), (24, 26, 30), (p[1] - 13) / 4), grain(p, "tail", 0.1))
    yellow = plain((226, 170, 56), "leg")
    m.box(body, (-2.5, 5, -4), (2.5, 11, 3), feathers)
    m.box(body, (-2, 5.5, 3), (2, 9.5, 5), feathers)
    m.box(neck, (-1.5, 9, 2), (1.5, 14, 5), ruff)
    m.box(neck, (-1, 13, 3), (1, 17, 7), head_p)
    m.box(neck, (-0.5, 14.5, 7), (0.5, 15.5, 9), yellow)
    plate(m, neck, (-0.5, 17, 2), (0.5, 19, 7), lambda p: p[1] < 18 or math.floor(p[2]) % 2 == 0, plain(red, "comb"))
    m.box(neck, (-0.5, 12, 6.5), (0.5, 14, 7.5), plain(red, "wattle"))
    m.box(tail, (-1, 8, -6), (1, 13, -3), dark_tail)
    m.box(tail, (-0.5, 10, -7), (0.5, 16, -4), dark_tail)
    for side in (1, -1):
        b = m.bone("wing%d" % side, (side * 2.5, 10.5, 1), body)
        lo, hi = ((2.5, 6.5, -4), (3.5, 10.5, 2)) if side > 0 else ((-3.5, 6.5, -4), (-2.5, 10.5, 2))
        plate(m, b, lo, hi, lambda p: p[1] > 6.4 + max(0, -1 - p[2]) * 0.6, feathers)
        b.motion["stand"] = lambda t, s=side: rot("z", s * 12 * max(0.0, wave(t, 4)) * (t < 0.25))
        b.motion["run"] = lambda t, s=side: rot("z", s * (40 + 30 * wave(t, 2)))
        leg = m.bone("leg%d" % side, (side * 1.5, 5, 0), body)
        m.box(leg, (side * 1.5 - 0.5, 1, -0.5), (side * 1.5 + 0.5, 5, 0.5), yellow)
        plate(m, leg, (side * 1.5 - 1.5, 0, -1), (side * 1.5 + 1.5, 1, 3), lambda p, c=side * 1.5: abs(p[0] - c) < 0.6 or 0 < p[2] < 2, yellow)
        swing(leg, "walk", "x", 32, 2, 0 if side > 0 else 0.5)
        swing(leg, "run", "x", 46, 2, 0 if side > 0 else 0.5)
    # Standing: peck at the ground twice, then look about.
    neck.motion["stand"] = lambda t: rot("x", 70 * max(0.0, wave(t, 2)) ** 2) if t < 0.5 else rot("y", 25 * wave(t, 2))
    swing(neck, "walk", "x", 9, 4)
    return m


# --------------------------------------------------------------------------
# Wild animals

RABBITS = {
    "brown": dict(coat=(134, 98, 66), back=(104, 74, 50), belly=(216, 200, 176)),
    "gold": dict(coat=(214, 164, 92), back=(190, 138, 70), belly=(244, 228, 196)),
    "white": dict(coat=(240, 238, 234), back=(230, 226, 222), belly=(250, 248, 246), eye=(196, 60, 70)),
    "white_splotched": dict(coat=(238, 236, 230), back=(234, 230, 224), belly=(248, 246, 242), splotch=(52, 46, 46)),
    "salt": dict(coat=(150, 146, 142), back=(122, 118, 116), belly=(222, 220, 216), pepper=(232, 230, 226)),
    "black": dict(coat=(46, 42, 44), back=(34, 32, 34), belly=(78, 72, 72), eye=(176, 132, 72)),
    "toast": dict(coat=(236, 224, 206), back=(230, 216, 196), belly=(246, 238, 226), points=(108, 72, 50)),
    "caerbannog": dict(coat=(242, 240, 236), back=(236, 232, 228), belly=(248, 244, 242), eye=(226, 20, 20), blood=(150, 16, 20)),
}


def rabbit(s):
    m = new_model((64, 64))
    body = m.bone("body", (0, 5, -2))
    chest = m.bone("chest", (0, 5, 1), body)
    head = m.bone("head", (0, 8, 4), chest)

    def marks(p, n):
        if s.get("splotch") and (p[1] > 6 and -4 < p[2] < -1 or p[2] > 7 and p[1] > 9):
            return s["splotch"]
        if s.get("pepper") and h01("pepper", *(math.floor(k) for k in p)) < 0.22:
            return s["pepper"]
        if s.get("points") and (p[2] > 7.5 and p[1] < 9 or p[1] < 1 or p[1] > 13):
            return s["points"]
        if s.get("blood") and p[2] > 7 and p[1] < 8:
            return s["blood"]
        return None

    fur = coat(s["coat"], s["back"], s["belly"], 7, 2.6, "rabbit", 0.05, marks)

    def face(p, n):
        if n[2] > 0 and abs(p[0]) < 0.6 and 8 < p[1] < 9 and p[2] > 8:
            return (206, 128, 128)
        if eye_at(n, p, 9, 6):
            return s.get("eye", BLACK)
        return fur(p, n)

    def ear(p, n):
        if n[2] > 0 and p[1] < 15:
            return s.get("points") or shade((222, 168, 160), 0.6 if s["coat"][0] < 80 else 1)
        return fur(p, n)

    m.box(body, (-2.5, 2, -6), (2.5, 8, 0), fur)
    m.box(chest, (-2, 2, 0), (2, 7, 4), fur)
    m.box(head, (-1.5, 6, 4), (1.5, 11, 8), face)
    m.box(head, (-1, 6.5, 8), (1, 9.5, 9), face)
    m.box(body, (-1.5, 5, -8), (1.5, 8, -6), plain(s["belly"], "scut"))
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side > 0 else (-b, -a)

        b = m.bone("ear%d" % side, (side * 1, 11, 5), head, qmul(rot("x", -14), rot("z", side * -8)))
        x0, x1 = span(0, 2)
        plate(m, b, (x0, 10.5, 4), (x1, 17.5, 5), lambda p: p[1] < 16.6 or abs(p[0]) < 1, ear)
        b.motion["stand"] = lambda t, s_=side: rot("x", -18 * max(0.0, wave(t, 3, 0.1 * s_)))
        thigh = m.bone("thigh%d" % side, (side * 2, 4, -4), body)
        x0, x1 = span(2, 3.0)
        m.box(thigh, (x0, 1, -5), (x1, 6, -1), fur)
        x0, x1 = span(1, 3)
        m.box(thigh, (x0, 0, -4), (x1, 1, 1), fur)
        fore = m.bone("fore%d" % side, (side * 1.5, 3, 3), chest)
        x0, x1 = span(1, 2)
        m.box(fore, (x0, 0, 2), (x1, 3, 4), fur)
        for name, angle in (("walk", 26), ("run", 44)):
            swing(thigh, name, "x", angle, 1, 0.0)
            swing(fore, name, "x", angle, 1, 0.45)
    for name, angle in (("walk", 8), ("run", 13)):  # hopping: rock from front to back
        swing(body, name, "x", angle, 1, 0.25)
    head.motion["stand"] = lambda t: rot("x", 3 * wave(t, 10))
    return m


WOLF = dict(coat=(134, 132, 130), back=(84, 82, 84), belly=(206, 200, 190), eye=(222, 174, 50))
TAME_WOLF = dict(coat=(158, 130, 100), back=(98, 78, 62), belly=(224, 212, 194), eye=BLACK)


def wolf(s, collar=False):
    """`collar` paints only the collar, in white, for the game to tint."""
    m = new_model((64, 64))
    body = m.bone("body", (0, 10, 0))
    neck = m.bone("neck", (0, 12, 5), body)
    head = m.bone("head", (0, 14, 8), neck)
    tail = m.bone("tail", (0, 12, -7), body, rot("x", -32))
    hidden = lambda p, n: None
    skin = (lambda f: hidden) if collar else (lambda f: f)
    fur = coat(s["coat"], s["back"], s["belly"], 11.4, 7.6, "wolf", 0.07)

    def face(p, n):
        x, y, z = p
        if 14 <= y < 15 and (abs(n[0]) and 10 < z < 11 or n[2] > 0 and 1 < abs(x) <= 2):
            return s["eye"]
        c = s["belly"] if y < 13 else mix(s["coat"], s["back"], (y - 14.5) / 1.5)
        return shade(c, grain(p, "face", 0.06))

    def muzzle(p, n):
        if p[2] > 14 and p[1] > 13 and (n[1] > 0 or n[2] > 0):
            return BLACK
        return shade(s["belly"] if p[1] < 13 else s["coat"], grain(p, "muzzle", 0.05))

    m.box(body, (-2.5, 7, -7), (2.5, 12, 1), skin(fur))
    m.box(body, (-3, 6.5, 1), (3, 13.5, 6), skin(fur))
    m.box(neck, (-2.5, 10, 5), (2.5, 15, 8), skin(fur))
    m.box(neck, (-3, 9.5, 6), (3, 15.5, 7), plain((236, 236, 236), "collar", 0.03) if collar else hidden)
    m.box(head, (-2.5, 11.5, 7), (2.5, 16.5, 11), skin(face))
    m.box(head, (-1.5, 11.5, 11), (1.5, 14.5, 15), skin(muzzle))
    plates(m, head, (1, 16.5, 8), (3, 19.5, 9), lambda p: p[1] < 17.5 or abs(p[0]) > 2 or p[1] < 18.5 and abs(p[0]) > 1, skin(plain(s["back"], "ear")))
    m.box(tail, (-1, 11, -10), (1, 13, -7), skin(fur))
    m.box(tail, (-1.5, 10.5, -16), (1.5, 13.5, -10), skin(lambda p, n: shade(mix(s["coat"], s["back"], (-13 - p[2]) / 2), grain(p, "brush", 0.08))))
    for bone in four_legs(m, body, (("fl", 1.75, 8, 4), ("fr", -1.75, 8, 4), ("bl", 1.75, 8, -5), ("br", -1.75, 8, -5)), 26, 40).values():
        x, z = bone.pivot[0], bone.pivot[2]
        low = lambda p, n: shade(s["belly"] if p[1] < 5 else s["coat"], grain(p, "leg", 0.06))
        m.box(bone, (x - 1, 0, z - 1), (x + 1, 7, z + 1), skin(low))
        m.box(bone, (x - 1, 0, z + 1), (x + 1, 1, z + 2), skin(low))
        if z < 0:
            m.box(bone, (x - 1.5, 5, z - 1.5), (x + 1.5, 10, z + 2.5), skin(fur))  # thigh
    head.motion["stand"] = lambda t: rot("y", 16 * wave(t))
    swing(tail, "stand", "y", 10, 2)
    swing(neck, "walk", "x", 4, 2)
    swing(tail, "walk", "y", 14)
    swing(body, "run", "x", 5, 1, 0.25)
    tail.motion["run"] = lambda t: rot("x", 26 + 6 * wave(t))
    return m


CATS = {
    "ocelot": dict(coat=(216, 168, 92), back=(192, 138, 66), belly=(244, 230, 200), rosette=(76, 50, 32), eye=(140, 170, 70)),
    "black": dict(coat=(44, 40, 44), back=(34, 32, 36), belly=(58, 54, 58), eye=(230, 190, 50)),
    "red": dict(coat=(218, 134, 66), back=(196, 108, 46), belly=(246, 226, 200), stripe=(174, 88, 36), eye=(110, 170, 80)),
    "siamese": dict(coat=(228, 212, 188), back=(212, 192, 164), belly=(240, 230, 212), points=(82, 62, 52), eye=(90, 160, 220)),
}


def cat(s):
    m = new_model((64, 64))
    body = m.bone("body", (0, 8, 0))
    head = m.bone("head", (0, 10, 6), body)
    tail1 = m.bone("tail1", (0, 9, -7), body, rot("x", 58))
    tail2 = m.bone("tail2", (0, 9, -12), tail1, rot("x", -30))

    def marks(p, n):
        x, y, z = (math.floor(k) for k in p)
        if s.get("rosette") and p[1] > 6 and not (n[1] < 0) and (x * 3 + y * 5 + z * 2) % 7 in (0, 1) and h01("r", x, y, z) < 0.85:
            return s["rosette"]
        if s.get("stripe") and p[1] > 6.4 and z % 3 == 0:
            return s["stripe"]
        if s.get("points") and (p[1] < 4 or p[2] < -7.2):
            return s["points"]
        return None

    fur = coat(s["coat"], s["back"], s["belly"], 8.6, 5.6, "cat", 0.04, marks)

    def face(p, n):
        x, y, z = p
        if n[2] > 0 and 10 < y < 11 and 0.8 < abs(x) < 2:
            return s["eye"]
        if eye_at(n, p, 10, 8):
            return s["eye"]
        if s.get("points") and z > 7 and y < 11:
            return shade(s["points"], grain(p, "face", 0.05))
        if n[1] > 0 and s.get("rosette") and abs(x) > 1:
            return s["rosette"]
        return shade(s["belly"] if y < 9 else s["coat"], grain(p, "face", 0.05))

    def nose(p, n):
        if n[2] > 0 and p[1] > 9 and abs(p[0]) < 0.6:
            return (196, 104, 104)
        return shade(s.get("points") or s["belly"], grain(p, "nose", 0.04))

    m.box(body, (-2, 5, -7), (2, 9, 1), fur)
    m.box(body, (-2, 5, 1), (2, 10, 5), fur)
    m.box(head, (-2, 8, 5), (2, 12, 9), face)
    m.box(head, (-1.5, 8, 9), (1.5, 10, 10), nose)
    plates(m, head, (0.5, 12, 6), (2.5, 14, 7), lambda p: p[1] < 13 or abs(p[0]) > 1.5, plain(s.get("points") or s["back"], "ear"))
    m.box(tail1, (-0.5, 8.5, -12), (0.5, 9.5, -7), fur)
    m.box(tail2, (-0.5, 8.5, -18), (0.5, 9.5, -12), plain(s.get("points") or s.get("rosette") or s["back"], "tail"))
    for bone in four_legs(m, body, (("fl", 1.25, 6, 4), ("fr", -1.25, 6, 4), ("bl", 1.25, 6, -5), ("br", -1.25, 6, -5)), 26, 42).values():
        x, z = bone.pivot[0], bone.pivot[2]
        m.box(bone, (x - 0.5, 0, z - 1), (x + 0.5, 6, z + 1), fur)
        m.box(bone, (x - 0.5, 0, z + 1), (x + 0.5, 1, z + 2), fur)
        if z < 0:
            m.box(bone, (x - 1, 3, z - 1.5), (x + 1, 7, z + 1.5), fur)
    head.motion["stand"] = lambda t: rot("y", 20 * wave(t))
    tail1.motion["stand"] = lambda t: rot("y", 14 * wave(t, 2))
    tail2.motion["stand"] = lambda t: rot("y", 26 * wave(t, 2, -0.15))
    swing(tail1, "walk", "y", 10)
    swing(tail2, "walk", "y", 16, 1, -0.15)
    swing(body, "run", "x", 6, 1, 0.25)
    return m


def polar_bear():
    """Long neck, sloping back and huge paws."""
    m = new_model((128, 64))
    cream = (236, 230, 212)
    body = m.bone("body", (0, 12, 0))
    neck = m.bone("neck", (0, 14, 8), body, rot("x", 10))
    head = m.bone("head", (0, 15, 14), neck)
    fur = coat(cream, (226, 216, 190), (216, 206, 182), 16, 7, "bear", 0.04)

    def face(p, n):
        return eye_at(n, p, 16, 16) or shade(cream, grain(p, "face", 0.04))

    def muzzle(p, n):
        if p[2] > 20 and p[1] > 14:
            return shade(BLACK, 1.3)
        return shade((222, 212, 190), grain(p, "muzzle", 0.04))

    def leg(p, n):
        if p[1] < 1 and n[2] > 0 and math.floor(p[0] * 2) % 2 == 0:
            return (70, 64, 60)  # claws
        return fur((p[0], p[1] + 8, p[2]), n)

    m.box(body, (-6, 6.5, -11), (6, 17, -1), fur)
    m.box(body, (-5.5, 7, -1), (5.5, 16.5, 8), fur)
    m.box(body, (-1.5, 13, -12), (1.5, 15, -11), fur)
    m.box(neck, (-4, 9, 7), (4, 17, 14), fur)
    m.box(head, (-3, 12, 13), (3, 18, 18), face)
    m.box(head, (-2, 12, 18), (2, 15, 22), muzzle)
    pair(m, head, (2, 18, 13), (4, 19, 15), plain((210, 198, 172), "ear"))
    for bone in four_legs(m, body, (("fl", 4, 8, 5), ("fr", -4, 8, 5), ("bl", 4, 8, -8), ("br", -4, 8, -8)), 20, 32).values():
        x, z = bone.pivot[0], bone.pivot[2]
        m.box(bone, (x - 2.5, 1, z - 2.5), (x + 2.5, 9, z + 2.5), leg)
        m.box(bone, (x - 3, 0, z - 2), (x + 3, 2, z + 4), leg)
    neck.motion["stand"] = lambda t: qmul(rot("y", 12 * wave(t)), rot("x", 4 * wave(t, 2)))
    swing(neck, "walk", "y", 7)
    swing(neck, "run", "x", 8)
    swing(body, "run", "x", 5, 1, 0.25)
    return m


# Colours in the order body, wing, wing tip, tail, face, beak.
PARROTS = {
    "blue": ((44, 92, 196), (32, 74, 170), (20, 40, 110), (30, 66, 160), (236, 196, 60), (44, 42, 46)),
    "green": ((74, 160, 62), (56, 136, 52), (40, 84, 150), (170, 60, 48), (226, 232, 214), (62, 56, 52)),
    "grey": ((146, 148, 156), (120, 122, 130), (72, 74, 82), (190, 40, 42), (218, 218, 220), (40, 38, 42)),
    "red_blue": ((204, 40, 38), (228, 182, 48), (36, 84, 184), (178, 34, 40), (238, 232, 222), (232, 222, 196)),
    "yellow_blue": ((240, 186, 40), (38, 120, 200), (26, 72, 160), (34, 104, 190), (240, 236, 228), (40, 38, 42)),
}


def parrot(colours):
    """A macaw in flight: these birds never land, so the model never perches."""
    body_c, wing_c, tip_c, tail_c, face_c, beak_c = colours
    m = new_model((64, 64))
    body = m.bone("body", (0, 8, 0), None, rot("x", -12))
    head = m.bone("head", (0, 9, 5), body)
    tail = m.bone("tail", (0, 8, -5), body)

    def face(p, n):
        if eye_at(n, p, 9, 7):
            return BLACK
        if abs(n[0]) and p[2] > 6 and p[1] < 11:
            return shade(face_c, grain(p, "cheek", 0.03))
        return shade(body_c, grain(p, "head", 0.05))

    def wing(p, n):
        c = mix(wing_c, tip_c, (0.5 - p[2]) / 2)
        if math.floor(p[0]) % 2 == 0 and p[2] < 0:
            c = shade(c, 0.85)
        return shade(c, grain(p, "wing", 0.05))

    def edge(p, reach):
        # Flight feathers: a stepped back edge that narrows towards the tip.
        return p[2] > -3.4 + max(0, abs(p[0]) - reach) * 0.55 + 0.5 * (math.floor(p[0]) % 2)

    plume = plain(body_c, "plume")
    m.box(body, (-2, 6, -5), (2, 10, 3), plume)
    m.box(body, (-1.5, 6.5, 3), (1.5, 10.5, 5), plume)
    m.box(head, (-1.5, 7.5, 5), (1.5, 11.5, 9), face)
    m.box(head, (-0.5, 8.5, 9), (0.5, 10.5, 11), plain(beak_c, "beak"))
    m.box(head, (-0.5, 7.5, 9.5), (0.5, 8.5, 10.5), plain(beak_c, "beak"))
    m.box(tail, (-1.5, 7.5, -10), (1.5, 8.5, -5), plain(tail_c, "tail"))
    m.box(tail, (-0.5, 7.5, -16), (0.5, 8.5, -10), plain(tip_c, "tail"))
    pair(m, body, (0.5, 5, -4), (1.5, 6, -2), plain((90, 84, 80), "foot"))
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side > 0 else (-b, -a)

        inner = m.bone("inner%d" % side, (side * 2, 9.5, 0), body)
        outer = m.bone("outer%d" % side, (side * 7, 9.5, 0), inner)
        x0, x1 = span(2, 7)
        plate(m, inner, (x0, 9, -4), (x1, 10, 3), lambda p: edge(p, 8), wing)
        x0, x1 = span(7, 13)
        plate(m, outer, (x0, 9, -4), (x1, 10, 3), lambda p: edge(p, 7) and p[2] < 3.4 - (abs(p[0]) - 7) * 0.3, wing)
        for name in ("stand", "walk", "run"):
            swing(inner, name, "z", side * 34, 4)
            swing(outer, name, "z", side * 26, 4, -0.16)
    for name in ("stand", "walk", "run"):
        swing(tail, name, "x", 5, 4, 0.5)
    return m


def bat():
    """Mostly wing, with ears bigger than its face."""
    m = new_model((64, 64))
    brown, skin_c = (98, 72, 56), (70, 48, 46)
    body = m.bone("body", (0, 12, 0), None, rot("x", 25))
    head = m.bone("head", (0, 14, 1), body, rot("x", -20))
    fur = coat(brown, (78, 56, 46), (138, 106, 82), 13, 9, "bat", 0.08)

    def face(p, n):
        if n[2] > 0 and 15 < p[1] < 16 and 0.5 < abs(p[0]) < 1.5:
            return BLACK
        return shade(brown, grain(p, "face", 0.07))

    def snout(p, n):
        if n[2] > 0 and p[1] < 14.5 and abs(p[0]) > 0.4:
            return WHITE  # fangs
        return shade((140, 98, 88), grain(p, "snout", 0.05))

    ear = lambda p, n: (164, 108, 100) if n[2] > 0 and p[1] < 19 else shade(brown, grain(p, "ear", 0.06))

    def membrane(p, n):
        # Finger bones fan out from the front edge.
        if p[2] > 2 or math.floor(abs(p[0]) + (2 - p[2]) * 0.35) % 4 == 0:
            return shade((112, 80, 68), grain(p, "finger", 0.05))
        return shade(skin_c, grain(p, "wing", 0.06))

    scallop = lambda p: p[2] > -3.6 + 1.6 * abs(math.sin(math.pi * abs(p[0]) / 5)) + max(0, abs(p[0]) - 8) * 0.5
    m.box(body, (-2, 8, -1.5), (2, 14, 1.5), fur)
    m.box(head, (-1.5, 13.5, -1), (1.5, 17.5, 3), face)
    m.box(head, (-1, 14, 3), (1, 15, 4), snout)
    plates(m, head, (0.5, 17.5, 0), (3.5, 21.5, 1), lambda p: p[1] < 20.6 - abs(abs(p[0]) - 2.2) * 0.8, ear)
    pair(m, body, (0.5, 6, -0.5), (1.5, 8, 0.5), plain(skin_c, "foot"))
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side > 0 else (-b, -a)

        inner = m.bone("inner%d" % side, (side * 2, 12.5, 0), body, rot("x", -25))
        outer = m.bone("outer%d" % side, (side * 7, 12.5, 0), inner)
        x0, x1 = span(2, 7)
        plate(m, inner, (x0, 12, -4), (x1, 13, 3), scallop, membrane)
        x0, x1 = span(7, 14)
        plate(m, outer, (x0, 12, -4), (x1, 13, 3), lambda p: scallop(p) and p[2] < 3.4 - (abs(p[0]) - 7) * 0.35, membrane)
        for name in ("stand", "walk", "run"):
            swing(inner, name, "z", side * 38, 4)
            swing(outer, name, "z", side * 32, 4, -0.18)
    return m


# --------------------------------------------------------------------------
# Monsters

SPIDERS = [
    dict(body=(66, 54, 48), dark=(40, 32, 32), band=(148, 112, 76), mark=(196, 60, 40), eye=(222, 40, 36)),
    dict(body=(52, 64, 72), dark=(30, 38, 46), band=(110, 134, 138), mark=(120, 206, 120), eye=(150, 240, 120)),
]


def spider(s):
    """Jointed legs that arch above the body, and eight eyes."""
    m = new_model((64, 64))
    body = m.bone("body", (0, 6, 0))
    rear = m.bone("abdomen", (0, 6, -2), body, rot("x", 10))

    def hair(p, n):
        return shade(s["body"] if h01("hair", *(math.floor(k) for k in p)) < 0.7 else s["dark"], grain(p, "hair", 0.07))

    def abdomen(p, n):
        x, y, z = p
        if n[1] > 0 and abs(x) < 2.6 - abs(((z + 7) % 4) - 2) and z > -11:
            return shade(s["mark"], grain(p, "mark", 0.06))
        return hair(p, n)

    def face(p, n):
        if n[2] > 0:
            big = 6 < p[1] < 7 and 0 < abs(p[0]) < 1
            small = 7 < p[1] < 8 and 1 < abs(p[0]) < 2 or 5 < p[1] < 6 and 1 < abs(p[0]) < 2
            if big or small:
                return s["eye"] if big else shade(s["eye"], 0.7)
        return eye_at(n, p, 7, 4) and shade(s["eye"], 0.7) or hair(p, n)

    m.box(body, (-2.5, 4, -2), (2.5, 7, 3), hair)
    m.box(body, (-2, 4, 3), (2, 8, 6), face)
    pair(m, body, (0.5, 2, 5), (1.5, 5, 7), plain(s["dark"], "jaw"))
    pair(m, body, (0.5, 1, 6), (1.5, 2, 7), plain((222, 210, 190), "fang"))
    m.box(rear, (-3.5, 4, -12), (3.5, 10, -3), abdomen)
    m.box(rear, (-2.5, 5, -14), (2.5, 9, -12), abdomen)
    m.box(rear, (-2.5, 10, -10), (2.5, 11, -5), abdomen)

    leg = lambda p, n: shade(s["band"] if math.floor(abs(p[0])) % 4 == 0 else s["dark"], grain(p, "leg", 0.07))
    # (joint z, how far the leg points forward)
    for i, (z, fan) in enumerate(((2.5, 48), (1, 16), (-0.5, -16), (-1.5, -46))):
        for side in (1, -1):
            def span(a, b):
                return (a, b) if side > 0 else (-b, -a)

            hip = m.bone("hip%d%d" % (i, side), (side * 2.5, 5.5, z), body, qmul(rot("y", side * -fan), rot("z", side * 38)))
            knee = m.bone("knee%d%d" % (i, side), (side * 9.5, 5.5, z), hip, rot("z", side * -98))
            x0, x1 = span(2.5, 9.5)
            m.box(hip, (x0, 5, z - 0.5), (x1, 6, z + 0.5), leg)
            x0, x1 = span(9.5, 20.5)
            m.box(knee, (x0, 5, z - 0.5), (x1, 6, z + 0.5), leg)
            phase = 0.0 if (i % 2 == 0) == (side > 0) else 0.5
            for name, angle, cycles in (("stand", 2, 1), ("walk", 14, 2), ("run", 20, 2)):
                hip.motion[name] = lambda t, a=angle, c=cycles, ph=phase, s_=side: qmul(
                    rot("y", a * wave(t, c, ph)), rot("z", s_ * a * 0.6 * max(0.0, wave(t, c, ph + 0.25))))
    swing(rear, "stand", "x", 3)
    return m


def demon_eye():
    """A floating, bloodshot eyeball that trails its torn nerves behind it."""
    m = new_model((128, 64))
    ball = m.bone("ball", (0, 14, 0))

    def eyeball(p, n):
        x, y, z = p[0], p[1] - 14, p[2]
        r = math.hypot(x, y)
        if z > 3 and n[2] > 0:
            if r < 1.6 and abs(x) < 1.1:
                return BLACK  # slit pupil
            if r < 3.2:
                ring = mix((250, 190, 40), (196, 60, 24), (r - 1.4) / 2)
                return shade(ring, grain(p, "iris", 0.12))
            if r < 4.3:
                return (90, 24, 24)
        spoke = abs(math.sin(math.atan2(y, x) * 4 + 0.9 * math.sin(z * 0.9)))
        redness = 0.25 + 0.75 * max(0.0, (2 - z) / 9)
        c = mix((236, 226, 210), (176, 34, 34), redness * 0.6 if spoke > 0.16 else 0.95)
        return shade(c, grain(p, "eye", 0.05))

    # Seven crossed boxes make the roundest ball this many corners allow.
    for rx, ry, rz in ((6, 3, 3), (3, 6, 3), (3, 3, 6), (5, 5, 3), (5, 3, 5), (3, 5, 5), (4, 4, 4)):
        m.box(ball, (-rx, 14 - ry, -rz), (rx, 14 + ry, rz), eyeball)
    flesh = lambda p, n: shade(mix((160, 34, 38), (92, 18, 30), (-9 - p[2]) / 8), grain(p, "nerve", 0.1))
    for i, (x, y) in enumerate(((0, 14), (3, 16), (-3, 16), (2.5, 11.5), (-2.5, 11.5))):
        first = m.bone("nerve%da" % i, (x, y, -6), ball, qmul(rot("y", x * 5), rot("x", (y - 14) * 6)))
        second = m.bone("nerve%db" % i, (x, y, -12), first)
        w = 1 if i == 0 else 0.5
        m.box(first, (x - w, y - w, -12), (x + w, y + w, -6), flesh)
        m.box(second, (x - 0.5, y - 0.5, -17 - i % 3), (x + 0.5, y + 0.5, -12), flesh)
        for name, cycles in (("stand", 2), ("walk", 2), ("run", 2)):
            swing(first, name, "y", 12, cycles, i * 0.21)
            swing(second, name, "x", 20, cycles, i * 0.17)
    ball.motion["stand"] = lambda t: qmul(rot("y", 14 * wave(t)), rot("x", 6 * wave(t, 2)))
    swing(ball, "walk", "x", 5)
    return m


def snowman():
    """Three round snowballs, a carrot, stick arms, a scarf and a felt hat."""
    m = new_model((128, 128), die=True)
    base = m.bone("base", (0, 0, 0))
    middle = m.bone("middle", (0, 10, 0), base)
    head = m.bone("head", (0, 19, 0), middle)

    def snow(p, n):
        c = mix((242, 247, 252), (204, 220, 238), (0.6 - n[1]) * 0.35)
        return shade(c, grain(p, "snow", 0.025) * grain(p, "lump", 0.025, 2))

    def buttons(p, n):
        if n[2] > 0 and abs(p[0]) < 1 and (12 < p[1] < 14 or 16 < p[1] < 18):
            return BLACK
        return snow(p, n)

    def face(p, n):
        if n[2] > 0:
            if 23 < p[1] < 25 and 1 < abs(p[0]) < 2:
                return BLACK
            if math.floor(p[1]) == 20 + (abs(p[0]) > 1.5) and abs(p[0]) < 3:
                return BLACK  # smile
        return snow(p, n)

    def ball(bone, y, r, h, paint):
        """A snowball from three crossed boxes: a wide belt and two rounded caps."""
        m.box(bone, (-r, y + 2, -r + 1), (r, y + h - 2, r - 1), paint)
        m.box(bone, (-r + 1, y + 2, -r), (r - 1, y + h - 2, r), paint)
        m.box(bone, (-r + 1, y, -r + 1), (r - 1, y + h, r - 1), paint)

    ball(base, 0, 7, 11, snow)
    ball(middle, 10, 5, 10, buttons)
    ball(head, 19, 4, 8, face)
    m.box(head, (-0.5, 21.5, 4), (0.5, 22.5, 8), plain((234, 126, 38), "carrot"))
    scarf = lambda p, n: shade((176, 36, 44) if math.floor(p[0] + p[2]) % 4 else (232, 214, 190), grain(p, "scarf", 0.05))
    m.box(middle, (-4.5, 18.5, -4.5), (4.5, 20.5, 4.5), scarf)
    m.box(middle, (2, 13.5, 4.5), (4, 18.5, 5.5), scarf)
    felt = lambda p, n: (176, 36, 44) if n[1] == 0 and 28 < p[1] < 29 else shade((52, 48, 58), grain(p, "felt", 0.07))
    m.box(head, (-5, 27, -5), (5, 28, 5), felt)
    m.box(head, (-3, 28, -3), (3, 32, 3), felt)
    bark = plain((104, 74, 48), "bark", 0.12)
    for side in (1, -1):
        def span(a, b):
            return (a, b) if side > 0 else (-b, -a)

        arm = m.bone("arm%d" % side, (side * 4, 16, 0), middle, rot("z", side * 24))
        x0, x1 = span(4, 13)
        m.box(arm, (x0, 15.5, -0.5), (x1, 16.5, 0.5), bark)
        x0, x1 = span(10, 11)
        m.box(arm, (x0, 16.5, -0.5), (x1, 18.5, 0.5), bark)
        x0, x1 = span(11, 12)
        m.box(arm, (x0, 13.5, -0.5), (x1, 15.5, 0.5), bark)
        swing(arm, "stand", "z", 5, 1, 0.1 * side)
        swing(arm, "walk", "x", 16, 1, 0 if side > 0 else 0.5)
        swing(arm, "run", "x", 28, 1, 0 if side > 0 else 0.5)
    swing(head, "stand", "y", 14)
    for name, angle in (("walk", 4), ("run", 7)):  # waddle
        swing(base, name, "z", angle)
        swing(middle, name, "z", -angle * 1.4)
    # Dying: the head tips off to one side as the body slumps.
    head.motion["die"] = lambda t: rot("z", 75 * t)
    middle.motion["die"] = lambda t: rot("x", 40 * t)
    base.motion["die"] = lambda t: rot("x", 45 * t)
    return m


BONE = (222, 214, 192)


def skeleton(weapon):
    """An open rib cage on a spine, so you can see through it."""
    m = new_model((64, 64), die=True, attack=True)
    root = m.bone("root", (0, 0, 0))
    hips = m.bone("hips", (0, 14, 0), root)
    chest = m.bone("chest", (0, 16, 0), hips)
    skull = m.bone("skull", (0, 24, 0), chest)
    jaw = m.bone("jaw", (0, 25, 0), skull)

    def bone(p, n):
        c = BONE if h01("chip", *(math.floor(k) for k in p)) > 0.1 else (184, 172, 146)
        return shade(c, grain(p, "bone", 0.05))

    def face(p, n):
        if n[2] > 0:
            if 27 < p[1] < 29 and 0.8 < abs(p[0]) < 2.6:
                return (150, 30, 24) if p[1] < 28 and 1 < abs(p[0]) < 2 else (34, 28, 28)
            if 26 < p[1] < 27 and abs(p[0]) < 0.8:
                return (60, 50, 46)
        return bone(p, n)

    teeth = lambda p, n: (92, 80, 68) if n[2] > 0 and p[1] > 24.5 and math.floor(p[0]) % 2 == 0 else bone(p, n)
    spine = lambda p, n: shade(bone(p, n), 0.8 if math.floor(p[1]) % 2 else 1)
    m.box(skull, (-3, 26, -3), (3, 31, 3), face)
    m.box(jaw, (-2.5, 24, -1), (2.5, 26, 3), teeth)
    m.box(chest, (-0.5, 15, -1.5), (0.5, 25, -0.5), spine)
    m.box(chest, (-4.5, 22.5, -1), (4.5, 23.5, 0), bone)  # collarbones
    for y, w in ((20.5, 3.5), (18.5, 3.5), (16.5, 2.5)):
        # A hollow hoop: two sides, a front with a gap, and the back.
        pair(m, chest, (w - 1, y, -1.5), (w, y + 1, 2.5), bone)
        pair(m, chest, (0.5, y, -1.5), (w - 1, y + 1, -0.5), bone)
        m.box(chest, (-w + 1, y, 1.5), (w - 1, y + 1, 2.5), bone)
    m.box(chest, (-0.5, 16.5, 2), (0.5, 22.5, 3), bone)
    m.box(hips, (-2.5, 13, -1.5), (2.5, 15, 1.5), bone)
    arms = {}
    for side in (1, -1):
        x = side * 5
        upper = m.bone("upper%d" % side, (x, 23, -0.5), chest)
        lower = m.bone("lower%d" % side, (x, 17, -0.5), upper)
        arms[side] = upper, lower
        m.box(upper, (x - 1, 22, -1.5), (x + 1, 24, 0.5), bone)
        m.box(upper, (x - 0.5, 17, -1), (x + 0.5, 22, 0), bone)
        m.box(lower, (x - 0.5, 12, -1), (x + 0.5, 17, 0), bone)
        m.box(lower, (x - 1, 10, -1.5), (x + 1, 12, 0.5), bone)
        lx = side * 1.75
        thigh = m.bone("thigh%d" % side, (lx, 13, 0), hips)
        shin = m.bone("shin%d" % side, (lx, 7, 0), thigh)
        m.box(thigh, (lx - 0.5, 7, -0.5), (lx + 0.5, 13, 0.5), bone)
        m.box(shin, (lx - 1, 6, -1), (lx + 1, 8, 1), bone)
        m.box(shin, (lx - 0.5, 1, -0.5), (lx + 0.5, 6, 0.5), bone)
        m.box(shin, (lx - 1, 0, -1), (lx + 1, 1, 3), bone)
        phase = 0 if side > 0 else 0.5
        for name, angle in (("walk", 26), ("run", 40)):
            swing(thigh, name, "x", angle, 1, phase)
            shin.motion[name] = lambda t, a=angle, ph=phase: rot("x", a * max(0.0, wave(t, 1, ph + 0.2)))
        thigh.motion["die"] = lambda t, s_=side: rot("z", s_ * 14 * t)

    hand = arms[-1][1]
    if weapon == "bow":
        wood, cord = plain((112, 72, 40), "wood", 0.08), (222, 220, 210)

        def bow(p, n):
            # The hand holds the grip at (y 11); the limbs curve back to the string.
            y, z = p[1] - 11, p[2]
            limb = 4.2 - y * y * 0.075
            if abs(z - limb) < 0.9:
                return wood(p, n)
            return cord if abs(z - 0.4) < 0.5 and abs(y) < 7 else None
        m.box(hand, (-5.5, 4, 0), (-4.5, 18, 5), bow)
    else:
        def sword(p, n):
            y, z = p[1], p[2]
            if z < 1:
                return (86, 58, 38) if 10.4 < y < 11.6 else None
            if z < 2:
                return (150, 118, 54)  # guard
            if z > 13 and not 10 < y < 11.4 or not 9.9 < y < 12.1:
                return None
            return shade((176, 178, 184) if y > 11 else (124, 122, 126), grain(p, "steel", 0.08) * (0.75 if h01("rust", math.floor(z)) < 0.2 else 1))
        m.box(hand, (-5.5, 9, -2), (-4.5, 13, 15), sword)

    # Arms: hang and sway, or come up to use the weapon.
    for side in (1, -1):
        upper, lower = arms[side]
        ph = 0.5 if side > 0 else 0.0
        upper.motion["stand"] = lambda t, p_=ph: rot("x", 3 * wave(t, 1, p_))
        lower.motion["stand"] = lambda t: rot("x", -14)
        swing(upper, "walk", "x", 20, 1, ph)
        swing(upper, "run", "x", 32, 1, ph)
        lower.motion["walk"] = lower.motion["run"] = lambda t: rot("x", -20)
        upper.motion["die"] = lambda t, s_=side: rot("z", s_ * 60 * t)
    if weapon == "bow":
        # Raise the bow arm, draw with the other hand, let go.
        draw = lambda t: min(1.0, t * 2) if t < 0.85 else (1 - t) / 0.15
        arms[-1][0].motion["attack"] = lambda t: rot("x", -80 * min(1.0, t * 4, (1 - t) * 4))
        arms[1][0].motion["attack"] = lambda t: qmul(rot("y", -30 * draw(t)), rot("x", -80 * min(1.0, t * 4, (1 - t) * 4)))
        arms[1][1].motion["attack"] = lambda t: rot("x", -60 * draw(t))
    else:
        arms[-1][0].motion["attack"] = lambda t: rot("x", -120 * math.sin(math.pi * t) ** 0.6)
        arms[-1][1].motion["attack"] = lambda t: rot("x", 25 - 45 * math.sin(math.pi * t))
        chest.motion["attack"] = lambda t: rot("y", 18 * wave(t))
    skull.motion["stand"] = lambda t: rot("y", 14 * wave(t))
    jaw.motion["attack"] = lambda t: rot("x", 16 * math.sin(math.pi * t))
    root.motion["die"] = lambda t: rot("x", -86 * t * t)
    return m


# --------------------------------------------------------------------------
# Output

def everything():
    """Yield (model file, [(texture file, model)]). The first model is the shape."""
    yield "salmon", [("salmon", salmon())]
    yield "cod", [("cod", cod())]
    yield "snapper", [("snapper_%d" % i, snapper(s)) for i, s in enumerate(SNAPPERS, 1)]
    yield "dolphin", [("dolphin", dolphin())]
    yield "turtle", [("turtle", turtle())]
    yield "cow", [("cow", cow(COW))]
    yield "pig", [("pig", pig())]
    yield "sheep", [("sheep", sheep()), ("sheep_shorn", sheep(shorn=True))]
    yield "chicken", [("chicken", chicken())]
    yield "rabbit", [("rabbit_" + k, rabbit(s)) for k, s in RABBITS.items()]
    yield "wolf", [("wolf", wolf(WOLF)), ("wolf_tame", wolf(TAME_WOLF)), ("wolf_collar", wolf(TAME_WOLF, collar=True))]
    yield "cat", [("cat_" + k, cat(s)) for k, s in CATS.items()]
    yield "polarbear", [("polarbear", polar_bear())]
    yield "parrot", [("parrot_" + k, parrot(c)) for k, c in PARROTS.items()]
    yield "bat", [("bat", bat())]
    yield "spider", [("spider", spider(SPIDERS[0])), ("spider_2", spider(SPIDERS[1]))]
    yield "demon_eye", [("demon_eye", demon_eye())]
    yield "snowman", [("snowman", snowman())]
    yield "skeleton", [("skeleton", skeleton("bow"))]
    yield "skeleton_fighter", [("skeleton_fighter", skeleton("sword"))]


def contact_sheet(sets, path, columns=6, cell=(300, 270)):
    from preview import draw
    shots = [(tex, m) for _, looks in sets for tex, m in looks if tex != "wolf_collar"]
    rows = -(-len(shots) // columns)
    sheet = Image.new("RGB", (columns * cell[0], rows * cell[1]), (255, 255, 255))
    pen = ImageDraw.Draw(sheet)
    for i, (tex, m) in enumerate(shots):
        x, y = i % columns * cell[0], i // columns * cell[1]
        points = [b.lo for b in m.boxes] + [b.hi for b in m.boxes]
        span = max(math.dist([min(p[k] for p in points) for k in range(3)], [max(p[k] for p in points) for k in range(3)]), 1)
        sheet.paste(draw(m, (cell[0] - 4, cell[1] - 4), zoom=250 / span), (x + 2, y + 2))
        pen.text((x + 8, y + 6), tex, fill=(20, 20, 20))
    sheet.save(path)


def main(game, sheet=None):
    out = lambda kind, name: os.path.join(game, MOBS, kind, "mesecraft_mobs_" + name)
    sets = list(everything())
    for name, looks in sets:
        with open(out("models", name + ".b3d"), "wb") as f:
            f.write(looks[0][1].b3d())
        for tex, m in looks:
            m.texture().save(out("textures", tex + ".png"), optimize=True)
    if sheet:
        contact_sheet(sets, sheet)


if __name__ == "__main__":
    main(*sys.argv[1:3])
