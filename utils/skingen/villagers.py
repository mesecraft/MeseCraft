#!/usr/bin/env python3
"""Draw the skins of the mobs_npc villagers, traders and Igors.

Original art for MeseCraft (AGPLv3, like the rest of the game). These replace
skins that came from skin-sharing sites without a license. Every figure is
built by person() from a short description: skin tone, hair, clothes and a
few extras. Nothing is traced or sampled from another skin.

Skins use the 64x32 layout of mobs_character.b3d, like skingen.py.

Usage: python3 villagers.py GAME_DIR
"""

import os
import sys

from skingen import P, PARTS, Skin, blotches, hexc, shade

SIDES = ("front", "back", "left", "right")

SKIN_TONES = {
    "fair": P("c89878", "d8a888", "e4b898", "f0c8a8"),
    "tan": P("a87850", "b88860", "c89870", "d4a880"),
    "brown": P("6a4630", "7a5238", "8a5e42", "9a6a4c"),
    "pale": P("9aa68e", "a8b49c", "b6c2aa", "c4ceb8"),      # Igor: sickly grey-green
}


def ramp(colour, steps=(0.8, 0.9, 1.0, 1.1)):
    """A four-step palette, dark to light, around one colour."""
    return [shade(hexc(colour), f) for f in steps]


def person(s, tone, hair, eyes, top, legs, shoes, hair_style="short", sleeves=12,
           beard=None, apron=None, belt=None, hood=None, robe=False, collar=None,
           child=False):
    """Paint a clothed figure. Colours are hex strings; None leaves a piece out."""
    skin = SKIN_TONES[tone]
    cloth = blotches(2, 0.45)

    # Bare skin everywhere first, then clothes on top of it.
    s.fill_all(skin, blotches(2, 0.5))
    s.fill("body", ramp(top), material=cloth)
    s.fill("arm", ramp(top), rows=(0, sleeves - 1), material=cloth)
    s.fill("arm", ramp(top), faces=("top",))
    s.fill("leg", ramp(legs), material=cloth)
    s.fill("leg", ramp(shoes), rows=(10, 11))
    s.fill("leg", ramp(shoes), faces=("bottom",))
    if robe:
        # A long robe hides the trousers down to the ankles.
        s.fill("leg", ramp(top), rows=(0, 8), material=cloth)
        s.band("leg", 8, 1, shade(hexc(top), 0.7))
    if collar:
        s.rect("body", "front", 2, 0, 4, 1, hexc(collar))
        s.rect("body", "front", 3, 1, 2, 1, hexc(collar))
    if apron:
        s.rect("body", "front", 1, 3, 6, 9, hexc(apron))
        s.rect("body", "front", 2, 1, 1, 2, hexc(apron))
        s.rect("body", "front", 5, 1, 1, 2, hexc(apron))
        s.rect("leg", "front", 0, 0, 4, 4, shade(hexc(apron), 0.95))
    if belt:
        s.band("body", 10, 1, hexc(belt))
        s.put("body", "front", 3, 10, hexc("d8b040"))
        s.put("body", "front", 4, 10, hexc("d8b040"))

    # Hair: the top and back of the head, a fringe and the sides.
    if hair and not hood:
        pal = ramp(hair)
        depth = {"short": 3, "long": 8, "bald": 0, "tuft": 1}[hair_style]
        if hair_style != "bald":
            s.fill("head", pal, faces=("top",), material=cloth)
            s.fill("head", pal, faces=("back",), rows=(0, max(depth, 4) - 1), material=cloth)
            s.fill("head", pal, faces=("left", "right"), rows=(0, depth - 1), material=cloth)
            s.fill("head", pal, faces=("front",), rows=(0, 0 if hair_style == "tuft" else 1), material=cloth)
        if hair_style == "long":
            # Long hair frames the face and falls onto the shoulders.
            for row in range(2, 8):
                s.put("head", "front", 0, row, pal[1])
                s.put("head", "front", 7, row, pal[1])
            s.rect("body", "back", 1, 0, 6, 3, pal[1])
        if hair_style == "tuft":
            for x in (1, 4, 6):
                s.put("head", "front", x, 1, pal[1])
    if hood:
        pal = ramp(hood)
        s.fill("head", pal, faces=("top", "back", "left", "right", "bottom"), material=cloth)
        s.fill("head", pal, faces=("front",), rows=(0, 1), material=cloth)
        for row in range(2, 8):
            s.put("head", "front", 0, row, pal[0])
            s.put("head", "front", 7, row, pal[0])

    # Face. A child's eyes sit lower and wider, which reads as a rounder face.
    row = 4 if child else 3
    white = hexc("f4f4f0")
    for x, pupil in ((1, 2), (5, 5)):
        s.rect("head", "front", x, row, 2, 1, white)
        s.put("head", "front", pupil, row, hexc(eyes))
    mouth = shade(skin[0], 0.72)
    s.rect("head", "front", 3, 6, 2, 1, mouth)
    if beard:
        pal = ramp(beard)
        s.rect("head", "front", 1, 5, 6, 3, pal[1])
        s.rect("head", "front", 3, 5, 2, 1, skin[2])       # upper lip
        s.rect("head", "front", 3, 6, 2, 1, mouth)
        for face in ("left", "right"):
            s.rect("head", face, 0, 5, 8, 3, shade(pal[1], 0.9))


# ---------------------------------------------------------------------------
# The skins. Each entry is (file name, function that paints it).
# ---------------------------------------------------------------------------


def npc(s):
    # A farmhand: green work shirt, brown trousers.
    person(s, "tan", "4a3220", "3a2a1a", "4e7a44", "5a4630", "2e2620",
           sleeves=6, belt="3a2a1c")


def npc2(s):
    # A villager in a long-sleeved blue dress with an apron.
    person(s, "fair", "8a4a22", "2e5a3a", "3e5e8e", "3e5e8e", "4a3424",
           hair_style="long", robe=True, apron="e4dcc8")


def npc_baby(s):
    # A child in a yellow smock.
    person(s, "fair", "b88a44", "3a5a8a", "d8b848", "6a7a9a", "5a4630",
           hair_style="short", sleeves=4, child=True)
    s.put("head", "front", 1, 5, hexc("e8a090"))           # rosy cheeks
    s.put("head", "front", 6, 5, hexc("e8a090"))


def trader(s):
    # A merchant in a red robe with gold trim and a full beard.
    person(s, "tan", "2a2420", "2a2018", "8e2e2a", "4a3a30", "2a2018",
           robe=True, beard="2a2420", belt="c8a040", collar="c8a040")
    s.band("arm", 11, 1, hexc("c8a040"))


def trader2(s):
    # A travelling trader: hooded green cloak over a leather jerkin.
    person(s, "brown", "1e1a16", "1e1612", "6a5236", "3a3a44", "2a2018",
           hood="2e5a3e", belt="2a2018")
    s.rect("body", "back", 0, 0, 8, 12, shade(hexc("2e5a3e"), 0.85))   # cloak
    s.rect("body", "front", 5, 6, 2, 3, hexc("8a6a3c"))                # coin pouch
    s.put("body", "front", 5, 6, hexc("d8b040"))


def trader3(s):
    # A shopkeeper: white shirt, purple waistcoat, greying hair.
    person(s, "fair", "8a8a88", "3a4a6a", "e8e4dc", "3a3440", "1e1a1a",
           collar="e8e4dc")
    s.rect("body", "front", 0, 1, 3, 9, hexc("5e3a78"))
    s.rect("body", "front", 5, 1, 3, 9, hexc("5e3a78"))
    s.fill("body", ramp("5e3a78"), faces=("back", "left", "right"), rows=(0, 9))
    for y in (3, 5, 7):
        s.put("body", "front", 3, y, hexc("d8b040"))       # buttons


# Igor, the lab servant: pale skin, ragged tunic, one eye larger than the
# other. The eight variants differ in tunic, hair and what has been done to them.
IGORS = (
    # tunic,    trousers, hair,     style,   extra
    ("5a4a36", "3a3228", "2a2a26", "tuft", "stitches"),
    ("4a4a52", "2e2e34", "2a2a26", "bald", "bandage"),
    ("6a3a30", "3a3228", "5a5a50", "tuft", "apron"),
    ("3e4e3a", "2e3028", "2a2a26", "short", "stitches"),
    ("5a5040", "44382a", "8a8a80", "bald", "apron"),
    ("3a3a44", "2a2a30", "3a2a20", "tuft", "bandage"),
    ("6a5a3a", "3a3228", "2a2a26", "bald", "stitches"),
    ("4e3e4e", "2e2a30", "5a5a50", "short", "apron"),
)


def igor(index):
    tunic, trousers, hair, style, extra = IGORS[index]

    def paint(s):
        person(s, "pale", hair, "7a1e1e", tunic, trousers, "1e1a16",
               hair_style=style, sleeves=5 + index % 3,
               apron="b8b4a4" if extra == "apron" else None, belt="2a2018")
        # The larger left eye, with a heavy brow over the other one.
        s.rect("head", "front", 1, 2, 2, 2, hexc("f4f4f0"))
        s.put("head", "front", 2, 3, hexc("7a1e1e"))
        s.rect("head", "front", 5, 2, 2, 1, shade(SKIN_TONES["pale"][0], 0.7))
        # A crooked mouth.
        s.rect("head", "front", 2, 6, 4, 1, hexc("4a3a34"))
        s.put("head", "front", 5, 5, hexc("4a3a34"))
        # A ragged hem: the tunic hangs lower in places.
        for face in SIDES:
            w = PARTS["leg"][face][2]
            for x in range(w):
                if s.rng.random() < 0.5:
                    s.put("leg", face, x, 0, shade(hexc(tunic), 0.85))
        if extra == "stitches":
            for y in (1, 3, 5):
                s.put("head", "front", 4, y, hexc("3a2a2a"))
            s.rect("head", "top", 4, 2, 1, 5, hexc("3a2a2a"))
        elif extra == "bandage":
            s.band("head", 1, 1, hexc("d8d4c4"))
            s.band("arm", 8, 2, hexc("d8d4c4"))
        elif extra == "apron":
            for x, y in ((2, 5), (5, 8), (3, 9)):
                s.put("body", "front", x, y, hexc("6a2a24"))   # old stains
    return paint


SKINS = [("mobs_npc.png", npc), ("mobs_npc2.png", npc2), ("mobs_npc_baby.png", npc_baby),
         ("mobs_trader.png", trader), ("mobs_trader2.png", trader2), ("mobs_trader3.png", trader3)]
SKINS += [("mobs_igor%s.png" % ("" if i == 0 else i + 1), igor(i)) for i in range(8)]


def main(game):
    out = os.path.join(game, "mods/MODULES/mobs_npc/textures")
    for filename, paint in SKINS:
        s = Skin(filename)
        paint(s)
        s.save(os.path.join(out, filename))


if __name__ == "__main__":
    main(sys.argv[1])
