#!/usr/bin/env python3
"""Draw small item icons and textures that replaced Minecraft look-alikes.

Original art for MeseCraft (AGPLv3, like the rest of the game).

Usage: python3 items.py GAME_DIR
"""
import os
import random
import sys

from PIL import Image


def coal_powder(path):
    """A low, wide heap of black powder with a few glinting grains."""
    rng = random.Random("coal_powder")
    im = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    # Half-width of the heap on each row, from its peak down to its base.
    rows = {7: 2, 8: 4, 9: 5, 10: 6, 11: 7, 12: 7, 13: 6}
    for y, half in rows.items():
        for x in range(8 - half, 8 + half):
            edge = x in (8 - half, 8 + half - 1) or y == 13
            shade = 18 if edge else rng.randint(30, 62)
            if not edge and y < 10 and x < 8:
                shade += 18  # light falls on the upper left of the heap
            im.putpixel((x, y), (shade, shade, shade + 4, 255))
    for _ in range(6):  # glinting grains
        y = rng.randint(8, 12)
        x = rng.randint(8 - rows[y] + 1, 8 + rows[y] - 2)
        im.putpixel((x, y), (120, 120, 128, 255))
    # Loose grains scattered beside the heap.
    for x, y in ((1, 13), (3, 14), (13, 14), (14, 12), (12, 14)):
        im.putpixel((x, y), (40, 40, 44, 255))
    im.save(path, optimize=True)


def metal_panel(seed):
    """A 16x16 brushed steel panel: dark frame, bevelled edge and corner rivets."""
    rng = random.Random(seed)
    im = Image.new("RGBA", (16, 16))
    for y in range(16):
        streak = rng.randint(-6, 6)  # brushing runs in horizontal streaks
        for x in range(16):
            v = 146 + streak + rng.randint(-4, 4)
            if x in (0, 15) or y in (0, 15):
                v = 52 + rng.randint(-4, 4)  # frame
            elif x == 1 or y == 1:
                v = 184  # light catches the top and left edge
            elif x == 14 or y == 14:
                v = 104  # shadow on the bottom and right edge
            im.putpixel((x, y), (v, v + 2, v + 8, 255))
    for x, y in ((3, 3), (12, 3), (3, 12), (12, 12)):
        im.putpixel((x, y), (206, 208, 214, 255))
        im.putpixel((x + 1, y + 1), (88, 90, 98, 255))
    return im


def drawers_controller(folder):
    """The drawer controller: a steel box with vents, an intake slot and status lights."""
    path = lambda face: os.path.join(folder, "drawers_controller_%s.png" % face)
    metal_panel("controller_top").save(path("top"), optimize=True)

    side = metal_panel("controller_side")
    for y in (5, 8, 11):  # three vent slots
        for x in range(5, 11):
            side.putpixel((x, y - 1), (110, 112, 120, 255))
            side.putpixel((x, y), (34, 34, 40, 255))
    side.save(path("side"), optimize=True)

    front = metal_panel("controller_front")
    for x in range(4, 12):  # intake slot, with a lip below it
        for y in (4, 5):
            front.putpixel((x, y), (24, 24, 30, 255))
        front.putpixel((x, 6), (190, 192, 198, 255))
    for x in (4, 6, 8):  # status lights
        front.putpixel((x, 10), (60, 200, 90, 255))
        front.putpixel((x, 11), (30, 110, 50, 255))
    front.putpixel((11, 10), (230, 170, 40, 255))
    front.putpixel((11, 11), (130, 90, 20, 255))
    front.save(path("front"), optimize=True)


# ---------------------------------------------------------------------------
# Television: eight programmes on a 14x11 screen, one frame each.
# ---------------------------------------------------------------------------

SCREEN_W, SCREEN_H = 14, 11


def hexrgb(s):
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), 255)


def tv_test_card(put, rng):
    """Colour bars over a grey scale."""
    bars = ("d8d8d8", "d8d040", "40d0d0", "40c848", "c848c8", "d04040", "4048d0")
    for x in range(SCREEN_W):
        for y in range(8):
            put(x, y, hexrgb(bars[x // 2]))
        v = 20 + x * 17
        for y in range(8, SCREEN_H):
            put(x, y, (v, v, v, 255))


def tv_sunrise(put, rng):
    """The sun coming up over the sea."""
    sky = ("2a3a78", "4a4a8a", "8a5a8a", "c8707a", "e8985a", "f4c060")
    for y in range(6):
        for x in range(SCREEN_W):
            put(x, y, hexrgb(sky[y]))
    for x, y in ((6, 4), (7, 4), (5, 5), (6, 5), (7, 5), (8, 5)):
        put(x, y, hexrgb("fff4b0"))
    for y in range(6, SCREEN_H):
        for x in range(SCREEN_W):
            glint = abs(x - 6.5) < 2 and rng.random() < 0.6
            put(x, y, hexrgb("f0c870" if glint else ("28507a", "224468")[(x + y) % 2]))


def tv_weather(put, rng):
    """The forecast: a green island on a blue map, with sun and rain symbols."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            put(x, y, hexrgb("2c5c9c"))
    for y, (x0, x1) in enumerate(((5, 8), (4, 10), (3, 11), (3, 11), (4, 12), (5, 11), (6, 10), (7, 9)), 2):
        for x in range(x0, x1 + 1):
            put(x, y, hexrgb("4c9c48" if (x + y) % 3 else "3e8a3e"))
    for x, y in ((4, 3), (5, 3), (4, 4), (5, 4)):          # sun in the north-west
        put(x, y, hexrgb("ffe050"))
    for x, y in ((8, 5), (9, 5), (10, 5), (9, 4)):          # cloud in the east
        put(x, y, hexrgb("e8e8f0"))
    for x, y in ((8, 7), (10, 7)):                          # rain under it
        put(x, y, hexrgb("90c8ff"))
    for x in range(SCREEN_W):                               # caption strip
        put(x, 0, hexrgb("183050"))


def tv_news(put, rng):
    """A newsreader at a desk, with a headline strip below."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            put(x, y, hexrgb("243c6c" if y < 8 else "8c2c2c"))
    for x in range(9, 13):                                  # picture behind the desk
        for y in range(1, 4):
            put(x, y, hexrgb("d8c060" if (x + y) % 2 else "b89838"))
    for x, y in ((4, 1), (5, 1), (4, 2), (5, 2)):           # hair and face
        put(x, y, hexrgb("3a2a1e" if y == 1 else "e0b090"))
    put(4, 3, hexrgb("e0b090"))
    put(5, 3, hexrgb("e0b090"))
    for x in range(3, 7):                                   # jacket
        for y in range(4, 7):
            put(x, y, hexrgb("3c3c48"))
    put(4, 4, hexrgb("e8e8e8"))
    put(5, 4, hexrgb("e8e8e8"))
    for x in range(1, 13):                                  # desk
        put(x, 7, hexrgb("7a5a3a"))
    for x in range(1, 13, 2):                               # headline text
        put(x, 9, hexrgb("f0f0f0"))


def tv_mese(put, rng):
    """An advert: a glowing mese crystal."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            d = abs(x - 6.5) + abs(y - 5)
            v = max(0, 60 - int(d * 9))
            put(x, y, (v + 12, v + 10, 6, 255))
    crystal = {2: (6, 7), 3: (5, 8), 4: (5, 8), 5: (4, 9), 6: (5, 8), 7: (5, 8), 8: (6, 7)}
    for y, (x0, x1) in crystal.items():
        for x in range(x0, x1 + 1):
            put(x, y, hexrgb("fff080" if x == x0 else "e8c020" if x < x1 else "a88010"))
    put(6, 3, hexrgb("ffffe0"))


def tv_match(put, rng):
    """A ball game seen from above: striped pitch, centre line, two teams."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            put(x, y, hexrgb("3c9440" if (x // 2) % 2 else "348438"))
    for y in range(SCREEN_H):
        put(7, y, hexrgb("d8f0d8"))
    for x, y in ((5, 5), (9, 5), (7, 3), (7, 7)):           # centre circle
        put(x, y, hexrgb("d8f0d8"))
    for x, y in ((2, 2), (4, 6), (3, 9), (6, 4)):
        put(x, y, hexrgb("e04040"))
    for x, y in ((11, 3), (10, 7), (12, 8), (8, 6)):
        put(x, y, hexrgb("4060e0"))
    put(7, 5, hexrgb("ffffff"))                             # the ball


def tv_moon(put, rng):
    """A documentary: a rocket on its way to the moon."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            put(x, y, hexrgb("ffffff" if rng.random() < 0.06 else "0a0c1c"))
    for y in range(1, 6):                                   # the moon, top right
        for x in range(8, 13):
            if (x - 10) ** 2 + (y - 3) ** 2 <= 5:
                put(x, y, hexrgb("c8c8c0" if (x * 3 + y) % 4 else "9c9c94"))
    for x, y, c in ((3, 6, "e04040"), (3, 7, "e0e0e8"), (3, 8, "e0e0e8"), (2, 8, "a0a0a8"),
                    (4, 8, "a0a0a8"), (3, 9, "ffb030"), (3, 10, "ff6020")):
        put(x, y, hexrgb(c))


def tv_static(put, rng):
    """No signal."""
    for y in range(SCREEN_H):
        for x in range(SCREEN_W):
            v = rng.choice((30, 70, 120, 170, 220))
            put(x, y, (v, v, v, 255))


def television(path):
    """The television's front: a dark case with one programme per animation frame."""
    programmes = (tv_test_card, tv_sunrise, tv_weather, tv_news, tv_mese, tv_match,
                  tv_moon, tv_static)
    case, edge, base = hexrgb("272727"), hexrgb("313232"), hexrgb("171818")
    im = Image.new("RGBA", (16, 16 * len(programmes)), case)
    for n, programme in enumerate(programmes):
        top = n * 16
        rng = random.Random("television_%d" % n)
        programme(lambda x, y, c, top=top: im.putpixel((x + 1, top + y + 1), c), rng)
        # Rounded screen corners, the grille under the screen and the stand.
        for x, y in ((1, 1), (14, 1), (1, 11), (14, 11)):
            im.putpixel((x, top + y), hexrgb("5a5a5a"))
        for x in (0, 15):
            im.putpixel((x, top), edge)
        for x in range(1, 13, 2):
            im.putpixel((x, top + 13), edge)
        im.putpixel((14, top + 13), hexrgb("00a020"))       # power light
        for x in range(16):
            im.putpixel((x, top + 15), base)
        im.putpixel((0, top + 14), base)
        im.putpixel((15, top + 14), base)
    im.save(path, optimize=True)


def main(game):
    coal_powder(os.path.join(game, "mods/mesecraft_torch/textures/mesecraft_torch_coal_powder.png"))
    drawers_controller(os.path.join(game, "mods/MODULES/drawers/textures"))
    television(os.path.join(game, "mods/mesecraft_television/textures/mesecraft_television_front_animated.png"))


if __name__ == "__main__":
    main(sys.argv[1])
