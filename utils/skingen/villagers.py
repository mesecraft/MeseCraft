#!/usr/bin/env python3
"""Draw the skins of the mobs_npc villagers, traders and Igors.

Original art for MeseCraft (AGPLv3, like the rest of the game). These replace
skins that came from skin-sharing sites without a license. Nothing is traced
or sampled from another skin.

Each character is described twice: its face is a small pixel map, drawn by
hand one letter per pixel, and its hair and clothes are calls to the helpers
of Figure. Figure shades everything the same way, so the fourteen skins look
like one set: light comes from above and in front, shadows lean towards blue
and highlights towards yellow.

Skins use the 64x32 layout of mobs_character.b3d, including the second head
layer ("hat"), which sits half a pixel outside the head. Hair, hats, hoods
and beards are painted there so they stand out from the face.

Usage: python3 villagers.py GAME_DIR
"""

import colorsys
import os
import random
import sys

from PIL import Image

from skingen import PARTS, box_faces

LAYOUT = dict(PARTS, hat=box_faces(32, 0, 8, 8, 8))
AROUND = ("front", "left", "back", "right")

# How much light each face of a box gets.
FACE_LIGHT = {"top": 0.16, "front": 0.0, "left": -0.08, "right": -0.08,
              "back": -0.13, "bottom": -0.3}
# Ordered dither: a fixed 2x2 pattern that turns a brightness between two
# palette steps into a neat checker instead of random speckle.
DITHER = ((-0.25, 0.25), (0.5, 0.0))


def ramp(colour, contrast=1.0):
    """Five shades of a colour, dark to light, with the hue shifted a little
    towards blue in the shadows and yellow in the highlights."""
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    shades = []
    for step in (-1.0, -0.5, 0.0, 0.5, 1.0):
        target = 0.67 if step < 0 else 0.14            # blue or yellow
        turn = ((target - h + 0.5) % 1.0 - 0.5) * 0.10 * abs(step)
        light = max(0.03, min(0.97, l + step * 0.17 * contrast * (0.6 + l)))
        sat = max(0.0, min(1.0, s * (1 - 0.18 * step)))
        rgb = colorsys.hls_to_rgb((h + turn) % 1.0, light, sat)
        shades.append(tuple(int(round(v * 255)) for v in rgb) + (255,))
    return shades


SKIN = {
    "fair": ramp("e2b08e", 0.55),
    "rosy": ramp("eab69a", 0.55),
    "tan": ramp("c08a5e", 0.55),
    "brown": ramp("845636", 0.55),
    # The Igors are not well.
    "pale": ramp("b9c4a6", 0.5),
    "grey": ramp("a9aeb0", 0.5),
    "sallow": ramp("c9c08e", 0.5),
    "ashen": ramp("c8bfc4", 0.5),
    "green": ramp("93ad84", 0.5),
}

WHITE = (240, 240, 236, 255)
DARK = (26, 22, 26, 255)


class Figure:
    """A 64x32 skin being painted."""

    def __init__(self, name, tone):
        self.img = Image.new("RGBA", (64, 32), (0, 0, 0, 0))
        self.px = self.img.load()
        self.rng = random.Random(name)
        self.skin = SKIN[tone]
        for part in PARTS:
            self.bare(part)

    # -- basic painting -------------------------------------------------------

    def put(self, part, face, x, y, colour):
        x0, y0, w, h = LAYOUT[part][face]
        if 0 <= x < w and 0 <= y < h:
            self.px[x0 + x, y0 + y] = colour

    def box(self, part, face, x, y, w, h, colour):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.put(part, face, xx, yy, colour)

    def cloth(self, part, pal, rows=None, faces=None, cols=None, relief=1.0, weave=1.0):
        """Fill faces of a part with a five-step palette, shaded as a rounded
        shape: lighter towards the top and the middle, darker at the edges.
        weave is how much fabric texture to add; skin is painted with none."""
        for face, (x0, y0, w, h) in LAYOUT[part].items():
            if faces and face not in faces:
                continue
            for y in range(h):
                if rows and not rows[0] <= y <= rows[1]:
                    continue
                for x in range(w):
                    if cols and not cols[0] <= x <= cols[1]:
                        continue
                    v = 0.5 + FACE_LIGHT[face]
                    if face in AROUND:
                        v += 0.16 * relief * (0.5 - y / h)
                        if x in (0, w - 1):
                            v -= 0.08 * relief
                    v += (DITHER[y % 2][x % 2] * 0.05 + (self.rng.random() - 0.5) * 0.05) * weave
                    # Half steps between the five shades keep the gradient gentle.
                    step = max(0.0, min(4.0, round(v * 8) / 2))
                    low = int(step)
                    self.px[x0 + x, y0 + y] = blend(pal[low], pal[min(4, low + 1)], step - low)

    def bare(self, part, pal=None, **where):
        """Bare skin: smooth, with only the gentle shading of a rounded limb."""
        self.cloth(part, pal or self.skin, relief=0.7, weave=0.0, **where)

    def ring(self, part, y, pal, height=1, shade=2):
        """A band right round a part: a belt, a cuff, a hem."""
        for face in AROUND:
            w = LAYOUT[part][face][2]
            drop = {"front": 0, "left": 1, "right": 1, "back": 1}[face]
            for yy in range(y, y + height):
                for x in range(w):
                    self.put(part, face, x, yy, pal[max(0, shade - drop)])

    def side(self, part, face, k, y, colour):
        """A pixel on a left or right face, k pixels back from the front edge."""
        w = LAYOUT[part][face][2]
        self.put(part, face, w - 1 - k if face == "right" else k, y, colour)

    # -- head -----------------------------------------------------------------

    def face(self, rows, hair=None, iris="3a2a1a", extra=None):
        """Paint the front of the head from eight strings of eight letters."""
        key = {".": self.skin[2], ",": self.skin[3], ":": self.skin[1], ";": self.skin[0],
               "w": WHITE, "e": rgba(iris), "p": DARK,
               "m": blend(self.skin[0], (110, 40, 40, 255), 0.6),
               "l": blend(self.skin[2], (200, 70, 80, 255), 0.55),
               "r": blend(self.skin[2], (226, 120, 110, 255), 0.45),
               "t": (232, 228, 210, 255)}
        if hair:
            key.update({"D": hair[0], "d": hair[1], "h": hair[2], "H": hair[3], "b": hair[0]})
        key.update(extra or {})
        for y, row in enumerate(rows):
            for x, letter in enumerate(row):
                if letter != " ":
                    self.put("head", "front", x, y, key[letter])

    def hair(self, pal, side=3, back=5, sideburn=0, top=True, layer="head"):
        """Hair on the top, sides and back of the head. side and back are how
        many rows it comes down; sideburn extends it in front of the ear."""
        if top:
            self.cloth(layer, pal, faces=("top",))
            # A parting: one lighter line along the top of the head.
            for y in range(1, 7):
                self.put(layer, "top", 2, y, pal[3])
        if back:
            self.cloth(layer, pal, faces=("back",), rows=(0, back - 1))
        if side:
            self.cloth(layer, pal, faces=("left", "right"), rows=(0, side - 1))
        for face in ("left", "right"):
            for y in range(side, side + sideburn):
                self.side(layer, face, 1, y, pal[1])
            # The ear, just below the hair.
            if side < 6 and layer == "head":
                self.side("head", face, 3, max(side, 3), self.skin[1])
                self.side("head", face, 4, max(side, 3), self.skin[3])

    def hat_band(self, pal, rows, brim=None):
        """A hat on the outer head layer: crown on top, sides down to `rows`.
        With brim, the lowest row is that palette instead."""
        self.cloth("hat", pal, faces=("top",))
        for face in AROUND:
            self.cloth("hat", pal, faces=(face,), rows=(0, rows - 1))
        if brim:
            self.ring("hat", rows - 1, brim, shade=3)

    def beard(self, pal, top=5, chest=0):
        """A beard on the outer layer, from row `top` down, round to the ears,
        and `chest` rows down the front of the body."""
        for y in range(top, 8):
            for x in range(8):
                if not (y < 7 and x in (3, 4) and y == top + 1):
                    self.put("hat", "front", x, y, blend(pal[2], pal[3], 0.5 * ((x + y) % 2)))
            for face in ("left", "right"):
                for k in range(0, 4):
                    self.side("hat", face, k, y, blend(pal[1], pal[2], 0.5 * ((k + y) % 2)))
        self.cloth("hat", pal, faces=("bottom",))
        for y in range(chest):
            inset = 1 + y * 2 // max(1, chest)
            for x in range(inset, 8 - inset):
                tip = pal[1] if y == chest - 1 else pal[2]
                self.put("body", "front", x, y, blend(tip, pal[3], 0.5 * ((x + y) % 2)))

    # -- clothes --------------------------------------------------------------

    def top(self, pal, sleeves=12):
        self.cloth("body", pal)
        self.cloth("arm", pal, rows=(0, sleeves - 1))
        self.cloth("arm", pal, faces=("top",))
        if sleeves < 12:
            self.ring("arm", sleeves - 1, pal, shade=1)       # the sleeve's edge

    def trousers(self, pal, boots=None, boot_rows=3):
        self.cloth("leg", pal)
        # The inside of each leg is in shadow where the legs meet.
        for y in range(12):
            self.side("leg", "left", 0, y, pal[1])
        if boots:
            self.cloth("leg", boots, rows=(12 - boot_rows, 11))
            self.cloth("leg", boots, faces=("bottom",))
            self.ring("leg", 12 - boot_rows, boots, shade=4)   # the boot's top edge
            self.ring("leg", 11, boots, shade=0)               # the sole

    def skirt(self, pal, length=9, hem=None):
        """A robe or dress hanging over the legs."""
        self.cloth("leg", pal, rows=(0, length - 1))
        for y in range(length):                                # a fold down each leg
            self.put("leg", "front", 3, y, pal[1])
            self.put("leg", "back", 0, y, pal[1])
        if hem:
            self.ring("leg", length - 1, hem, shade=3)

    def gloves(self, pal, rows=2):
        self.cloth("arm", pal, rows=(12 - rows, 11))
        self.cloth("arm", pal, faces=("bottom",))

    def belt(self, pal, y=9, buckle="d8b040"):
        self.ring("body", y, pal)
        if buckle:
            self.box("body", "front", 3, y, 2, 1, rgba(buckle))

    def collar(self, pal, deep=2):
        """An open V at the neck, showing what is underneath."""
        for y in range(deep):
            for x in range(3 - (deep - 1 - y), 5 + (deep - 1 - y)):
                self.put("body", "front", x, y, pal[2 if y else 1])

    def buttons(self, colour, rows=(2, 4, 6, 8), x=4):
        for y in rows:
            self.put("body", "front", x, y, rgba(colour))

    def apron(self, pal, top=2, bib=True, length=4):
        """An apron tied at the waist, with a bib and neck straps if asked."""
        self.box("body", "front", 1, 6, 6, 6, pal[2])
        for y in range(6, 12):
            self.put("body", "front", 1, y, pal[1])
            self.put("body", "front", 6, y, pal[3])
        if bib:
            self.box("body", "front", 2, top, 4, 6 - top, pal[3])
            for y in range(0, top):
                self.put("body", "front", 2, y, pal[1])
                self.put("body", "front", 5, y, pal[1])
        self.ring("body", 6, pal, shade=1)                      # the ties
        self.box("body", "back", 3, 6, 2, 2, pal[3])            # the bow
        if length:
            self.box("leg", "front", 0, 0, 4, length, pal[2])
            self.box("leg", "front", 0, length - 1, 4, 1, pal[1])

    def save(self, path):
        self.img.save(path, optimize=True)


def rgba(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def blend(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3)) + (255,)


# ---------------------------------------------------------------------------
# Villagers
# ---------------------------------------------------------------------------


def npc(f):
    """A farmer: straw hat, stubble, checked shirt with braces, patched knees."""
    hair, straw = ramp("5a3c22"), ramp("d8b860")
    f.hair(hair, side=4, back=6, sideburn=1)
    f.face(("hhhhhhhh",
            "hh....hh",
            ".bb..bb.",
            ".we..ew.",
            "..:,,:..",
            ".s.::.s.",
            "ss.mm.ss",
            ".ssssss."), hair, iris="4a6a8a", extra={"s": blend(SKIN["tan"][1], hair[1], 0.45)})
    f.hat_band(straw, 2, brim=ramp("ecd484"))
    for y in range(0, 8, 2):                                   # the straw's weave
        for x in range(y // 2 % 2, 8, 2):
            f.put("hat", "top", x, y, straw[1])

    shirt = ramp("b8483c")
    f.top(shirt, sleeves=5)
    for y in range(0, 12, 3):                                  # checks
        f.ring("body", y, shirt, shade=1)
    for x in (2, 5):
        for y in range(12):
            f.put("body", "front", x, y, shirt[3] if y % 3 else shirt[2])
    f.collar(f.skin, 2)
    braces = ramp("4a3524")
    for x in (1, 6):
        f.box("body", "front", x, 0, 1, 9, braces[2])
        f.box("body", "back", x, 0, 1, 9, braces[1])
    f.belt(braces, 9)
    f.trousers(ramp("4f5f86"), boots=ramp("3a2a1e"))
    f.box("leg", "front", 1, 4, 2, 2, ramp("7a6a5a")[3])         # knee patch


def npc2(f):
    """A villager: auburn hair to the shoulders, blue dress, white apron."""
    hair = ramp("a24e24")
    f.hair(hair, side=8, back=8)
    f.face(("hhHHhhhh",
            "hhhH..hh",
            "h:....:h",
            "hwe..ewh",
            "h.r,.r.h",
            "h..:...h",
            "h..ll..h",
            "hh....hh"), hair, iris="3e7a4a")
    f.hair(hair, side=8, back=8, layer="hat")
    f.box("body", "back", 1, 0, 6, 3, hair[1])                  # hair over the shoulders
    f.box("body", "back", 2, 3, 4, 1, hair[0])

    dress = ramp("4668a8")
    f.top(dress, sleeves=8)
    f.ring("arm", 7, ramp("e8e4d8"), shade=3)                   # white cuffs
    f.collar(ramp("e8e4d8"), 2)
    f.skirt(dress, length=10, hem=ramp("2e4678"))
    f.cloth("leg", ramp("5a4030"), rows=(10, 11))               # shoes
    f.cloth("leg", ramp("5a4030"), faces=("bottom",))
    f.apron(ramp("e4dfd0"), top=2, length=6)


def npc_baby(f):
    """A child: untidy blond hair, freckles, a gap-toothed grin, striped jumper."""
    hair = ramp("d8a848")
    f.hair(hair, side=3, back=5)
    f.face(("HhHHhHhH",
            "hHhhHhhh",
            "h.hh.h.h",
            ".we..ew.",
            ".we..ew.",
            "rf.::.fr",
            "..mtmm..",
            "........"), hair, iris="3a6aa8", extra={"f": blend(SKIN["rosy"][1], (150, 90, 50, 255), 0.5)})
    f.hair(hair, side=2, back=3, layer="hat")
    for x in (1, 4, 6):                                        # tufts that stick up in front
        f.put("hat", "front", x, 0, hair[3])
        f.put("hat", "front", x, 1, hair[2])

    jumper, stripe = ramp("e2a83a"), ramp("c8562e")
    f.top(jumper, sleeves=9)
    for y in (2, 5, 8):
        f.ring("body", y, stripe)
        if y < 9:
            f.ring("arm", y, stripe)
    f.trousers(ramp("5e7a4e"), boots=ramp("7a4a2c"), boot_rows=2)
    f.bare("leg", rows=(6, 9))             # short trousers, bare shins
    f.ring("leg", 5, ramp("5e7a4e"), shade=1)
    f.put("leg", "front", 2, 7, blend(f.skin[1], (150, 60, 50, 255), 0.5))   # a scraped knee


# ---------------------------------------------------------------------------
# Traders
# ---------------------------------------------------------------------------


def trader(f):
    """A prosperous merchant: felt cap with a gold pin, black beard, red robe."""
    hair, cap, gold = ramp("2a2426"), ramp("6a2a4a"), ramp("d8a838")
    f.hair(hair, side=5, back=6)
    f.face(("hhhhhhhh",
            "h......h",
            "hbbb.bbb",
            ".we..ew.",
            "..:,,:..",
            ".hhhhhh.",
            "hhhmmhhh",
            "hhhhhhhh"), hair, iris="3a2a1a")
    f.hat_band(cap, 2)
    f.put("hat", "front", 5, 1, gold[3])
    f.put("hat", "front", 5, 0, gold[4])
    f.beard(hair, top=5, chest=2)

    robe = ramp("9a2e2c")
    f.top(robe)
    f.skirt(robe, length=10, hem=gold)
    f.cloth("leg", ramp("3a2a22"), rows=(10, 11))
    f.cloth("leg", ramp("3a2a22"), faces=("bottom",))
    f.box("body", "front", 3, 2, 2, 3, ramp("e8dcc0")[2])       # cream undershirt
    for y in range(2, 5):                                      # gold-edged neckline
        f.put("body", "front", 2, y, gold[2])
        f.put("body", "front", 5, y, gold[2])
    f.box("body", "front", 3, 5, 2, 1, gold[2])
    f.ring("arm", 9, gold, shade=3)                             # wide sleeves, gold cuff
    f.ring("arm", 10, robe, shade=1)
    sash = ramp("d8a838")
    f.ring("body", 8, sash, height=2, shade=3)
    f.box("body", "front", 1, 9, 2, 3, sash[2])                 # the sash's hanging end
    f.put("body", "front", 6, 7, gold[4])                       # a purse on a cord
    f.box("body", "front", 6, 8, 1, 2, ramp("5a3c22")[2])


def trader2(f):
    """A travelling trader: green hood and cloak, scarf, pack on the back."""
    hair, hood = ramp("1e1a1c"), ramp("3a6a48")
    f.hair(hair, side=3, back=4)
    stubble = blend(SKIN["brown"][1], hair[1], 0.5)
    f.face(("hhhhhhhh",
            "hh....hh",
            ".bb..bb.",
            ".we..ew.",
            "..:,..x.",
            "..:..:x.",
            ".ssmmss.",
            "..ssss.."), hair, iris="2a1e16", extra={"s": stubble, "x": blend(SKIN["brown"][3], (230, 190, 170, 255), 0.6)})
    # The hood: top, back and sides, open at the front with a shadowed rim.
    f.cloth("hat", hood, faces=("top", "back", "left", "right", "bottom"))
    f.box("hat", "front", 0, 0, 8, 1, hood[1])
    for y in range(1, 8):
        f.put("hat", "front", 0, y, hood[1])
        f.put("hat", "front", 7, y, hood[1])
    f.put("hat", "front", 1, 1, hood[0])
    f.put("hat", "front", 6, 1, hood[0])

    f.top(ramp("7a5a3a"), sleeves=10)                           # leather jerkin
    f.cloth("arm", ramp("c8b890"), rows=(3, 9))                 # linen sleeves
    f.ring("arm", 9, ramp("5a4028"), shade=2)
    f.gloves(ramp("4a3424"), rows=2)
    for y in (2, 4, 6):                                        # jerkin lacing
        f.put("body", "front", 3, y, ramp("c8b890")[3])
        f.put("body", "front", 4, y, ramp("c8b890")[1])
    scarf = ramp("b84a2e")
    f.ring("body", 0, scarf, height=2, shade=3)
    f.box("body", "front", 5, 2, 2, 3, scarf[2])
    f.put("body", "front", 5, 4, scarf[1])
    f.belt(ramp("3a2a1e"), 9)
    f.box("body", "front", 0, 10, 2, 2, ramp("8a6a3c")[2])       # belt pouches
    f.box("body", "front", 6, 10, 2, 2, ramp("8a6a3c")[1])
    # Cloak and pack behind.
    f.cloth("body", hood, faces=("back",))
    pack = ramp("8a6a3c")
    f.box("body", "back", 1, 2, 6, 7, pack[2])
    f.box("body", "back", 1, 2, 6, 1, pack[3])
    f.box("body", "back", 1, 8, 6, 1, pack[1])
    f.box("body", "back", 2, 4, 4, 1, pack[0])                  # strap
    f.put("body", "back", 4, 4, rgba("d8b040"))
    f.box("body", "back", 1, 0, 6, 1, ramp("c8b890")[2])        # bedroll on top
    f.trousers(ramp("4a4652"), boots=ramp("3a2a1e"), boot_rows=4)


def trader3(f):
    """A shopkeeper: bald on top, round glasses, grey moustache, waistcoat."""
    hair = ramp("9a9a9c")
    f.hair(hair, side=4, back=5, top=False)
    f.bare("head", faces=("top",))
    for face in ("left", "right", "back"):                     # bald above a ring of hair
        f.bare("head", faces=(face,), rows=(0, 1))
    frame = rgba("3a3238")
    f.face(("..,,,...",
            "h......h",
            "hbb..bbh",
            "gwegGewg",
            ".gg,,gg.",
            ".HHHHHH.",
            ".H.mm.H.",
            "........"), hair, iris="4a6a8a", extra={"g": frame, "G": frame})
    for face in ("left", "right"):                             # the glasses' arms
        for k in range(0, 4):
            f.side("head", face, k, 3, frame)

    shirt, vest = ramp("ece8e0"), ramp("5e3a78")
    f.top(shirt)
    f.ring("arm", 9, ramp("b8b4c0"), shade=2)                   # sleeve garters
    f.cloth("body", vest, faces=("back", "left", "right"))
    f.box("body", "front", 0, 1, 3, 9, vest[2])
    f.box("body", "front", 5, 1, 3, 9, vest[2])
    for y in range(1, 10):
        f.put("body", "front", 0, y, vest[1])
        f.put("body", "front", 7, y, vest[1])
        f.put("body", "front", 5, y, vest[3])
    f.put("body", "front", 2, 10, vest[2])                      # waistcoat points
    f.put("body", "front", 5, 10, vest[2])
    f.buttons("d8b040", rows=(3, 5, 7, 9), x=5)
    f.box("body", "front", 3, 0, 2, 1, rgba("8a2e3a"))          # bow tie
    f.put("body", "front", 6, 6, rgba("d8b040"))                # watch chain
    f.put("body", "front", 7, 7, rgba("d8b040"))
    f.trousers(ramp("3a3642"), boots=ramp("201c20"), boot_rows=2)


# ---------------------------------------------------------------------------
# Igors: eight servants of eight different laboratories
# ---------------------------------------------------------------------------


def stitches(f, part, face, points):
    for x, y in points:
        f.put(part, face, x, y, rgba("3a2a30"))


def igor(f):
    """The classic: lank black hair, one great staring eye, a rope-belted sack."""
    hair = ramp("26242a")
    f.hair(hair, side=6, back=7, sideburn=0)
    f.face(("dddddddd",
            "dhd.d..d",
            "d.bbb...",
            "d.www.bb",
            "d.wpw.ew",
            "d..::.k.",
            ".mtmtmm.",
            "...::..."), hair, iris="7a2020", extra={"k": blend(SKIN["pale"][1], (120, 90, 70, 255), 0.6)})
    f.box("hat", "front", 0, 0, 2, 6, hair[1])                  # a hank of hair over one side
    f.box("hat", "front", 2, 0, 6, 1, hair[1])
    f.put("hat", "front", 0, 6, hair[0])
    f.put("hat", "front", 1, 1, hair[3])
    f.cloth("hat", hair, faces=("top",))

    sack = ramp("7a6444")
    f.top(sack, sleeves=6)
    f.ring("arm", 5, sack, shade=0)
    f.collar(f.skin, 2)
    for x, y in ((1, 3), (5, 6), (2, 8), (6, 2)):               # coarse weave and a patch
        f.put("body", "front", x, y, sack[1])
    f.box("body", "front", 5, 3, 2, 2, ramp("5a6a4a")[2])
    stitches(f, "body", "front", ((5, 3), (6, 4)))
    rope = ramp("c8b078")
    f.ring("body", 9, rope, shade=3)
    f.box("body", "front", 2, 10, 1, 2, rope[2])                # knot and loose end
    f.box("body", "back", 2, 1, 4, 3, sack[4])                  # the hump, catching the light
    f.box("body", "back", 3, 0, 2, 1, sack[4])
    f.trousers(ramp("4a4038"), boots=None)
    f.bare("leg", rows=(9, 11))            # barefoot, ragged hems
    f.bare("leg", faces=("bottom",))
    for face in AROUND:
        for x in range(4):
            if (x + len(face)) % 2:
                f.put("leg", face, x, 9, ramp("4a4038")[1])


def igor2(f):
    """Patchwork: sewn together from two people, bald, in a stained lab apron."""
    other = SKIN["grey"]
    f.bare("head", other, faces=("left", "back"))
    for face in ("top", "bottom"):
        f.bare("head", other, faces=(face,), cols=(4, 7))
    f.face(("...Soooo",
            "....Sooo",
            ".bb.Sbbo",
            ".weSoyOo",
            "...Sooro",
            "....Sooo",
            ".mmmSmmo",
            "...Soooo"), ramp("3a3436"), iris="5a3a1e",
           extra={"o": other[2], "O": WHITE, "y": rgba("c8a020"), "S": rgba("3a2a30")})
    for y in range(8):                                         # the seam goes over the top
        f.put("head", "top", 3 + y % 2, y, rgba("3a2a30"))
    for k, y in ((2, 2), (2, 5)):                               # bolts at the temples
        for face in ("left", "right"):
            f.side("head", face, k, y, rgba("8a8a92"))

    f.top(ramp("5a5a66"), sleeves=7)
    f.bare("arm", other, rows=(7, 11))             # the arms are someone else's
    f.bare("arm", other, faces=("bottom",))
    f.ring("arm", 7, [rgba("3a2a30")] * 5)
    f.apron(ramp("c8c4b4"), top=1, length=5)
    for x, y in ((2, 4), (4, 8), (5, 7), (3, 9)):               # old stains
        f.put("body", "front", x, y, rgba("7a3a30"))
    f.put("leg", "front", 1, 2, rgba("7a3a30"))
    f.cloth("leg", ramp("3a3a44"), rows=(5, 11))
    f.cloth("leg", ramp("3a3a44"), faces=("back", "left", "right"))
    f.cloth("leg", ramp("2a2628"), rows=(9, 11))
    f.cloth("leg", ramp("2a2628"), faces=("bottom",))


def igor3(f):
    """Bandaged: head wrapped over one eye, wild red hair escaping, long coat."""
    hair, wrap = ramp("a03a22"), ramp("d4cfbe")
    f.hair(hair, side=5, back=6, sideburn=1)
    f.face(("hhhhhhhh",
            "hh.....h",
            "....bbb.",
            "....ew..",
            "...,:...",
            "..:..:..",
            "..mmmm..",
            "........"), hair, iris="4a7a4a")
    # The bandage runs round the head at a slant and hides the left eye.
    slant = {"front": (3, 3, 2, 2, 1, 1, 0, 0), "left": (0, 0, 0, 0, 1, 1, 1, 1),
             "back": (1, 1, 2, 2, 2, 3, 3, 3), "right": (3, 3, 3, 3, 3, 3, 3, 3)}
    for face, tops in slant.items():
        for x, top in enumerate(tops):
            for y in (top, top + 1):
                f.put("hat", face, x, y, wrap[3 if (x + y) % 3 else 1])
    f.put("hat", "front", 1, 3, rgba("8a3a30"))                 # it has bled through
    f.put("hat", "front", 2, 4, rgba("7a3028"))
    for x in (0, 3, 5, 7):                                     # hair bursting out above it
        f.put("hat", "front", x, 0, hair[3])
    f.cloth("hat", hair, faces=("top",))

    coat = ramp("3e3a4a")
    f.top(coat)
    f.skirt(coat, length=6)
    f.collar(ramp("8a8478"), 3)
    f.buttons("8a8a92", rows=(4, 6, 8), x=3)
    f.buttons("8a8a92", rows=(4, 6, 8), x=5)
    f.ring("arm", 8, wrap, height=2, shade=3)                   # a bandaged wrist
    f.put("arm", "front", 1, 9, wrap[1])
    f.trousers(ramp("4a4640"), boots=ramp("2a2424"), boot_rows=3)
    f.skirt(coat, length=5)
    f.ring("leg", 4, coat, shade=0)


def igor4(f):
    """The lab hand: brass goggles, white hair on end, leather apron, big gloves."""
    hair, brass = ramp("d8d8d0"), ramp("b88a3a")
    f.hair(hair, side=4, back=6)
    lens = rgba("6ad0a0")
    f.face(("hHhHHhHh",
            "HhHhhHhH",
            "kGGkkGGk",
            "kGLkkGLk",
            ".kk,,kk.",
            "..:..:..",
            ".mttttm.",
            "..:mm:.."), hair, extra={"k": brass[2], "G": lens, "L": rgba("c8ffe0")})
    strap = ramp("4a3424")
    for face in ("left", "right", "back"):                     # goggle strap
        for x in range(8):
            f.put("head", face, x, 2, strap[2])
    f.cloth("hat", hair, faces=("top",))
    for face in AROUND:                                        # hair standing on end
        for x in range(8):
            f.put("hat", face, x, 0, hair[2 + (x % 2) * 2])
            if (x * 3 + len(face)) % 4 == 0:
                f.put("hat", face, x, 1, hair[3])

    f.top(ramp("d8d4c8"), sleeves=8)                            # white lab shirt
    f.gloves(ramp("3a3a3e"), rows=4)                            # heavy rubber gloves
    f.ring("arm", 8, ramp("5a5a60"), shade=4)
    f.apron(ramp("7a5234"), top=1, length=7)
    f.box("body", "front", 4, 7, 2, 2, ramp("5a3c24")[2])        # pocket with a tool in it
    f.put("body", "front", 5, 6, rgba("c8c8d0"))
    f.put("body", "front", 2, 3, rgba("6ad0a0"))                # a splash of something green
    f.put("body", "front", 3, 4, rgba("4aa880"))
    f.trousers(ramp("4a4a56"), boots=ramp("26262a"), boot_rows=4)
    f.box("leg", "front", 0, 0, 4, 7, ramp("7a5234")[2])
    f.box("leg", "front", 0, 6, 4, 1, ramp("7a5234")[1])


def igor5(f):
    """Hooded: a face lost in shadow except for two pale eyes, robe to the ground."""
    hood = ramp("3a3040")
    shadow = blend(SKIN["ashen"][0], hood[0], 0.55)
    f.face(("qqqqqqqq",
            "qQQQQQQq",
            "qQQQQQQq",
            "qyQQQQyq",
            "qQQ;;QQq",
            "q:;..;:q",
            "q:.mm.:q",
            "qq.,,.qq"), extra={"q": hood[0], "Q": shadow, "y": rgba("e8e0a0")})
    f.cloth("head", hood, faces=("top", "back", "left", "right", "bottom"))
    f.cloth("hat", hood, faces=("top", "back", "left", "right"))
    f.box("hat", "front", 0, 0, 8, 2, hood[2])
    f.box("hat", "front", 0, 1, 8, 1, hood[1])
    for y in range(2, 8):
        f.put("hat", "front", 0, y, hood[1 + (y < 5)])
        f.put("hat", "front", 7, y, hood[1 + (y < 5)])
    f.put("hat", "top", 4, 6, hood[4])                          # the hood's point

    f.top(hood)
    f.skirt(hood, length=12)
    f.cloth("leg", hood, faces=("bottom",))
    f.ring("leg", 11, hood, shade=0)
    cord = ramp("b0a070")
    f.ring("body", 8, cord, shade=3)
    f.box("body", "front", 5, 9, 1, 3, cord[2])
    f.put("body", "front", 5, 11, cord[4])
    f.ring("arm", 8, hood, shade=0)                             # deep sleeves
    f.bare("arm", SKIN["ashen"], rows=(10, 11))
    f.bare("arm", SKIN["ashen"], faces=("bottom",))
    for y in range(1, 8):                                      # the robe's opening
        f.put("body", "front", 3, y, hood[0])
    f.put("body", "front", 4, 2, rgba("8a8a92"))                # a key on a chain
    f.put("body", "front", 4, 3, rgba("c8c8d0"))


def igor6(f):
    """The butler: widow's peak, hollow cheeks, tailcoat and white gloves."""
    hair = ramp("1e1c22")
    f.hair(hair, side=3, back=4, sideburn=2)
    f.face(("dddddddd",
            "ddHdddhd",
            "d..dd..d",
            ".bb..bb.",
            ".we..ew.",
            ".;:,,:;.",
            "..dmmd..",
            "...::..."), hair, iris="5a6a7a")

    coat, shirt = ramp("26242c"), ramp("ecebe6")
    f.top(coat)
    f.box("body", "front", 3, 0, 2, 9, shirt[3])                 # shirt front
    f.box("body", "front", 3, 0, 2, 1, rgba("1a1a1e"))           # black tie
    f.put("body", "front", 3, 1, shirt[1])
    for y in range(1, 8):                                       # lapels
        f.put("body", "front", 2, y, coat[3])
        f.put("body", "front", 5, y, coat[3])
    f.buttons("8a8a92", rows=(3, 5, 7), x=4)
    f.box("body", "front", 2, 9, 4, 3, ramp("4a4652")[2])        # striped waistcoat hem
    f.gloves(shirt, rows=3)
    f.ring("arm", 8, shirt, shade=2)                             # a sliver of cuff
    f.trousers(ramp("3a3842"), boots=ramp("141216"), boot_rows=2)
    for y in range(10):                                         # pinstripes
        f.put("leg", "front", 1, y, ramp("3a3842")[4])
        f.put("leg", "back", 2, y, ramp("3a3842")[3])
    f.box("leg", "back", 0, 0, 4, 5, coat[2])                    # coat tails
    f.box("leg", "back", 0, 4, 4, 1, coat[0])
    f.put("leg", "back", 3, 4, ramp("3a3842")[2])


def igor7(f):
    """The gravedigger: flat cap, ginger stubble, scarf and a mud-caked coat."""
    hair, cap = ramp("b06a2a"), ramp("5a5a52")
    f.hair(hair, side=4, back=5, sideburn=2)
    stubble = blend(SKIN["sallow"][1], hair[1], 0.5)
    f.face(("hhhhhhhh",
            "hh....hh",
            "hbb..bbh",
            ".we..ew.",
            "s.:,,:us",
            "ss:..:ss",
            "sssmmsss",
            ".ssssss."), hair, iris="5a4a2a", extra={"s": stubble, "u": rgba("5a4a38")})
    f.hat_band(cap, 2)
    f.box("hat", "front", 0, 1, 8, 1, cap[0])                    # the cap's peak, in shadow
    f.box("hat", "front", 1, 2, 6, 1, cap[1])
    f.put("hat", "top", 4, 4, cap[4])                            # the button on top

    coat, mud = ramp("5a4e3c"), rgba("3e3226")
    f.top(coat)
    f.skirt(coat, length=4)
    scarf = ramp("3a5a6a")
    f.ring("body", 0, scarf, height=2, shade=3)
    f.box("body", "front", 2, 2, 2, 4, scarf[2])
    f.put("body", "front", 2, 5, scarf[4])
    f.put("body", "front", 3, 5, scarf[1])
    f.buttons("2a2420", rows=(3, 6, 9), x=5)
    f.box("body", "front", 5, 7, 2, 2, coat[1])                  # a torn pocket
    f.put("body", "front", 6, 9, coat[0])
    f.gloves(ramp("6a5a4a"), rows=2)
    f.bare("arm", rows=(11, 11))            # fingerless
    f.trousers(ramp("4a4238"), boots=ramp("2e2620"), boot_rows=4)
    f.skirt(coat, length=4)
    for part, n in (("leg", 14), ("body", 5), ("arm", 4)):       # mud, thickest at the boots
        for _ in range(n):
            face = f.rng.choice(AROUND)
            _, _, w, h = LAYOUT[part][face]
            y = h - 1 - int(f.rng.random() ** 2 * (h // 2))
            f.put(part, face, f.rng.randrange(w), y, mud)


def igor8(f):
    """The old retainer: bald, white beard to the belt, monocle, patched robe."""
    hair, gold = ramp("dcdcd6"), rgba("d8b040")
    f.hair(hair, side=6, back=7, top=False)
    for face in ("left", "right", "back"):
        f.bare("head", faces=(face,), rows=(0, 2))
    f.face(("..,,,,..",
            ".,......",
            ".OO..HHH",
            "OweO.ew.",
            ".OO,:...",
            "..:..:..",
            "...mm...",
            "........"), hair, iris="6a7a8a", extra={"O": gold})
    for y in range(4, 8):                                       # monocle chain
        f.put("head", "front", 0, y, gold if y % 2 else f.skin[2])
    f.beard(hair, top=5, chest=7)
    f.put("hat", "front", 3, 6, blend(f.skin[0], (110, 40, 40, 255), 0.6))
    f.put("hat", "front", 4, 6, blend(f.skin[0], (110, 40, 40, 255), 0.6))

    robe = ramp("5a4468")
    f.top(robe)
    f.beard(hair, top=5, chest=7)
    f.skirt(robe, length=11, hem=ramp("3a2c48"))
    f.cloth("leg", ramp("6a5a4a"), rows=(11, 11))                # slippers
    f.cloth("leg", ramp("6a5a4a"), faces=("bottom",))
    f.box("leg", "front", 0, 5, 2, 2, ramp("6a5a7a")[3])          # patches
    f.box("body", "back", 4, 6, 3, 3, ramp("7a5a4a")[2])
    stitches(f, "body", "back", ((4, 6), (6, 8)))
    f.ring("body", 9, ramp("8a7a50"), shade=2)
    f.ring("arm", 9, ramp("3a2c48"), shade=2)
    f.put("body", "front", 7, 10, rgba("c8c8d0"))                # a ring of keys
    f.put("body", "front", 7, 11, rgba("8a8a92"))
    f.put("body", "front", 6, 11, rgba("c8c8d0"))


# file name -> (skin tone, function that paints the character)
SKINS = {
    "mobs_npc.png": ("tan", npc),
    "mobs_npc2.png": ("fair", npc2),
    "mobs_npc_baby.png": ("rosy", npc_baby),
    "mobs_trader.png": ("tan", trader),
    "mobs_trader2.png": ("brown", trader2),
    "mobs_trader3.png": ("fair", trader3),
    "mobs_igor.png": ("pale", igor),
    "mobs_igor2.png": ("green", igor2),
    "mobs_igor3.png": ("sallow", igor3),
    "mobs_igor4.png": ("grey", igor4),
    "mobs_igor5.png": ("ashen", igor5),
    "mobs_igor6.png": ("ashen", igor6),
    "mobs_igor7.png": ("sallow", igor7),
    "mobs_igor8.png": ("pale", igor8),
}


def main(game):
    out = os.path.join(game, "mods/MODULES/mobs_npc/textures")
    for filename, (tone, paint) in SKINS.items():
        figure = Figure(filename, tone)
        paint(figure)
        figure.save(os.path.join(out, filename))


if __name__ == "__main__":
    main(sys.argv[1])
