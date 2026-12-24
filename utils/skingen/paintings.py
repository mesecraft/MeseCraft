#!/usr/bin/env python3
"""Draw the wall paintings, the Mushroom Lover award and the bedrock texture.

Original art for MeseCraft (AGPLv3, like the rest of the game). These replaced
pictures of other people's characters (Pepe, Pikachu, Mario, ...) and a texture
marked "all rights reserved".

The menu icon is made here too: it is Minetest Game's mese crystal by VanessaE
(CC BY-SA 3.0), doubled in size.

Each painting is named after the wool colour used to craft it, so that colour
should stand out in the picture.

Usage: python3 paintings.py GAME_DIR
"""
import math
import os
import random
import sys

from PIL import Image, ImageDraw

SIZE = 64


def rgb(s):
    return tuple(int(s[k:k + 2], 16) for k in (0, 2, 4))


def mix(a, b, f):
    return tuple(int(a[k] + (b[k] - a[k]) * f) for k in range(3))


class Canvas:
    """A 64x64 canvas with a gradient background and soft-shaded shapes."""

    def __init__(self, name, top, bottom):
        self.rng = random.Random("painting_" + name)
        self.img = Image.new("RGB", (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.img)
        for y in range(SIZE):
            self.draw.line((0, y, SIZE, y), fill=mix(rgb(top), rgb(bottom), y / (SIZE - 1)))

    def blob(self, x0, y0, x1, y1, colour, depth=0.35):
        """An ellipse lit from the upper left; depth 0 gives a flat one."""
        c = rgb(colour)
        cx, cy, rx, ry = (x0 + x1) / 2, (y0 + y1) / 2, (x1 - x0) / 2, (y1 - y0) / 2
        for y in range(max(0, int(y0)), min(SIZE, int(y1) + 1)):
            for x in range(max(0, int(x0)), min(SIZE, int(x1) + 1)):
                dx, dy = (x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry
                if dx * dx + dy * dy <= 1:
                    light = 1 + depth * (0.3 - 0.6 * (dx + dy))
                    self.img.putpixel((x, y), tuple(min(255, int(v * light)) for v in c))

    def poly(self, points, colour):
        self.draw.polygon(points, fill=rgb(colour))

    def rect(self, x, y, w, h, colour):
        self.draw.rectangle((x, y, x + w - 1, y + h - 1), fill=rgb(colour))

    def line(self, points, colour, width=1):
        self.draw.line(points, fill=rgb(colour), width=width)

    def dot(self, x, y, colour):
        if 0 <= x < SIZE and 0 <= y < SIZE:
            self.img.putpixel((int(x), int(y)), rgb(colour))

    def eye(self, x, y, colour="101010"):
        self.rect(x, y, 3, 3, colour)
        self.dot(x, y, "ffffff")

    def speckle(self, count, colours, box=(0, 0, SIZE, SIZE)):
        for _ in range(count):
            self.dot(self.rng.randrange(box[0], box[2]), self.rng.randrange(box[1], box[3]),
                     self.rng.choice(colours))

    def finish(self):
        """Add brush strokes (short runs of slightly lighter or darker paint) and a frame."""
        px = self.img.load()
        for y in range(SIZE):
            x = 0
            while x < SIZE:
                stroke = self.rng.randint(2, 6)
                f = self.rng.uniform(0.94, 1.06)
                for k in range(x, min(SIZE, x + stroke)):
                    px[k, y] = tuple(min(255, int(v * f)) for v in px[k, y])
                x += stroke
        self.draw.rectangle((0, 0, 63, 63), outline=rgb("4a2e18"))
        self.draw.rectangle((1, 1, 62, 62), outline=rgb("9a6a34"))
        self.draw.rectangle((2, 2, 61, 61), outline=rgb("2e1c10"))
        return self.img


def white():
    """A llama in a scarf, enjoying the snow."""
    c = Canvas("white", "a8c4dc", "e4ecf4")
    c.poly([(0, 44), (16, 26), (30, 44)], "c4d2e2")
    c.poly([(34, 44), (52, 22), (64, 40), (64, 44)], "b4c6da")
    c.rect(0, 43, 64, 21, "f0f4fa")
    c.blob(22, 38, 56, 64, "f4efe4", 0.25)              # body
    c.rect(24, 22, 11, 26, "efe8da")                    # neck
    c.poly([(23, 12), (25, 3), (28, 12)], "e0d6c4")     # ears
    c.poly([(31, 12), (34, 3), (36, 12)], "e0d6c4")
    c.blob(20, 9, 38, 26, "f8f4ea", 0.2)                # head
    c.blob(15, 16, 29, 27, "e6dac6", 0.2)               # muzzle
    c.eye(26, 14)
    c.rect(17, 19, 3, 2, "6a5040")
    c.line([(17, 24), (22, 24)], "8a6a54")
    c.rect(23, 31, 13, 5, "c83a3a")                     # scarf
    c.rect(31, 35, 5, 12, "b02e2e")
    c.speckle(70, ["ffffff"])
    return c


def grey():
    """An elephant spraying water over itself."""
    c = Canvas("grey", "d4d8dc", "b4b8be")
    c.rect(0, 52, 64, 12, "8a8e92")
    c.blob(6, 22, 46, 60, "84888e")                     # body
    c.rect(11, 48, 9, 13, "74787e")
    c.rect(31, 48, 9, 13, "74787e")
    c.blob(30, 14, 54, 40, "9498a0")                    # head
    c.blob(23, 14, 41, 40, "787c84")                    # ear
    c.blob(26, 18, 38, 36, "8a8088", 0.15)
    c.line([(50, 32), (55, 34), (58, 28), (57, 19), (52, 12)], "6e727a", 6)   # trunk
    c.eye(44, 22)
    c.poly([(46, 34), (54, 40), (46, 38)], "ece8da")    # tusk
    for k in range(26):
        a = math.pi + c.rng.random() * math.pi
        r = c.rng.uniform(3, 15)
        c.dot(48 + r * 1.3 * math.cos(a), 13 + r * 0.6 * math.sin(a), c.rng.choice(["5c9cc4", "88bcdc"]))
    return c


def black():
    """A black cat on a window sill at night."""
    c = Canvas("black", "10131f", "232a44")
    c.speckle(40, ["d8dcf0", "8a90b0"], (4, 4, 60, 40))
    c.blob(38, 7, 54, 23, "f0ecc8", 0.12)               # moon
    c.rect(0, 52, 64, 12, "2c2220")                     # sill
    c.rect(0, 52, 64, 2, "4a3a34")
    c.blob(16, 28, 42, 58, "07070a", 0)                 # body
    c.blob(17, 15, 39, 35, "0b0b10", 0)                 # head
    c.poly([(18, 22), (18, 9), (27, 17)], "0b0b10")
    c.poly([(38, 22), (38, 9), (29, 17)], "0b0b10")
    c.line([(40, 54), (50, 55), (53, 49), (50, 44)], "07070a", 4)   # tail
    for x in (21, 31):
        c.blob(x, 22, x + 5, 27, "e8d020", 0)
        c.rect(x + 2, 22, 1, 5, "0b0b10")
    c.rect(27, 28, 2, 1, "c07080")
    c.line([(12, 27), (20, 29)], "4a4a58")
    c.line([(36, 29), (44, 27)], "4a4a58")
    return c


def red():
    """Red tulips in a jug."""
    c = Canvas("red", "3a2428", "583438")
    c.rect(0, 50, 64, 14, "7a4a2c")
    heads = [(14, 20), (24, 11), (35, 9), (46, 15), (52, 26), (20, 30), (31, 21), (42, 28)]
    for x, y in heads:
        c.line([(x, y), (32, 46)], "3e7a34", 2)
    for x, y in ((10, 38), (54, 38)):
        c.poly([(32, 46), (x, y - 6), (x + 3, y + 2)], "4c8e3c")
    for x, y in heads:
        c.blob(x - 5, y - 5, x + 5, y + 6, "d42a2a")
        for dx in (-4, 0, 3):                           # petal tips
            c.poly([(x + dx - 1, y - 3), (x + dx, y - 8), (x + dx + 2, y - 3)], "e84838")
    c.blob(21, 40, 43, 61, "d8d0c0")                    # jug
    c.rect(26, 38, 12, 5, "c8bea8")
    c.rect(24, 49, 16, 2, "4a6a9a")
    return c


def yellow():
    """A rubber duck riding out a storm."""
    c = Canvas("yellow", "5c5a50", "c8a848")
    c.line([(12, 3), (17, 12), (13, 13), (19, 24)], "fff4b0", 2)   # lightning
    c.blob(10, 28, 50, 56, "f4c81c")                    # body
    c.poly([(10, 40), (4, 28), (18, 34)], "e8b814")     # tail
    c.blob(29, 10, 51, 33, "fcd834")                    # head
    c.blob(17, 34, 36, 48, "e0ac10")                    # wing
    c.poly([(48, 20), (59, 22), (48, 27)], "e86a18")    # beak
    c.line([(48, 23), (57, 23)], "a84410")
    c.eye(41, 17)
    for row, colour in ((46, "3e7a9a"), (52, "2e6484"), (58, "204e6c")):
        for x in range(64):
            y = row + int(3 * math.sin(x / 4.5 + row))
            c.line([(x, y), (x, 63)], colour)
            c.dot(x, y, "d8ecf4")
    return c


def green():
    """A capybara soaking in a pond with an orange on its head."""
    c = Canvas("green", "5c9a48", "8cc060")
    for x, h in ((3, 30), (11, 24), (50, 26), (58, 32)):   # trees
        c.rect(x, h, 3, 16, "5a3e26")
        c.blob(x - 7, h - 20, x + 10, h + 4, "2f6e30")
    c.rect(0, 42, 64, 22, "4a9a84")                     # pond
    c.blob(14, 28, 54, 58, "8a6038")                    # body
    c.blob(10, 18, 38, 44, "a07444")                    # head
    c.blob(6, 27, 24, 43, "80582f", 0.2)                # snout
    c.rect(8, 30, 3, 3, "38241a")
    c.line([(8, 38), (16, 38)], "4a3020")
    c.line([(20, 26), (24, 26)], "20140e", 2)           # contented, closed eye
    c.blob(29, 15, 36, 23, "6e4a28")                    # ear
    c.blob(17, 8, 28, 19, "f08a1c")                     # orange
    c.rect(22, 7, 2, 2, "3a7a2c")
    for y in range(49, 64):                             # water in front of the body
        for x in range(64):
            c.dot(x, y, "4a9a84" if (x + 3 * y) % 11 else "9ad4be")
    for x, y in ((6, 56), (46, 53), (53, 59)):          # lily pads
        c.blob(x - 4, y - 1, x + 6, y + 3, "3c8a38", 0.2)
    return c


def cyan():
    """A whale blowing a spout."""
    c = Canvas("cyan", "a8ecec", "54c8cc")
    c.blob(44, 6, 56, 18, "fcf4c0", 0.05)
    for a in range(-4, 5):                              # spout
        for t in range(12):
            c.dot(24 + a * t / 5, 24 - 3 * t + abs(a) * t * t / 24, "f0ffff")
    c.blob(6, 24, 48, 58, "1c8a9c")                     # body
    c.poly([(42, 40), (54, 30), (56, 42), (46, 50)], "1c8a9c")
    c.poly([(53, 33), (46, 20), (58, 26)], "187a8c")    # flukes
    c.poly([(53, 33), (62, 20), (58, 32)], "187a8c")
    c.eye(14, 38)
    c.line([(9, 45), (15, 47), (20, 45)], "0c4c58")
    for x in range(64):
        y = 47 + int(2 * math.sin(x / 3.5))
        c.line([(x, y), (x, 63)], "18a4ac")
        c.dot(x, y, "e8ffff")
        if x % 3:
            c.dot(x, y + 6, "50d0d4")
    return c


def blue():
    """An octopus having tea."""
    c = Canvas("blue", "102c66", "1c4a94")
    c.speckle(30, ["6aa0e0", "4a80c8"], (3, 3, 61, 44))
    c.rect(0, 56, 64, 8, "c0a878")
    for k, x in enumerate((10, 18, 27, 36, 44)):        # arms
        c.line([(32, 36), (x, 46), (x - 4 + 2 * k, 57)], "3c78dc", 5)
        c.dot(x, 48, "a8c8f8")
    c.line([(40, 34), (50, 38), (52, 32)], "3c78dc", 4)
    c.blob(17, 8, 45, 42, "4a88ec")                     # head
    for x in (22, 34):
        c.blob(x, 23, x + 7, 31, "f4f8ff", 0)
        c.rect(x + 2, 26, 3, 4, "101830")
    c.line([(28, 35), (31, 37), (35, 35)], "183a80")
    c.rect(48, 23, 10, 8, "f0ece0")                     # cup
    c.rect(58, 25, 2, 4, "f0ece0")
    c.rect(49, 24, 8, 2, "8a4a1c")
    c.line([(51, 20), (52, 17), (51, 14)], "a8c0e0")
    c.line([(55, 20), (56, 17), (55, 14)], "a8c0e0")
    return c


def magenta():
    """A flamingo at sunset."""
    c = Canvas("magenta", "6a1c6a", "f05aa0")
    c.blob(8, 24, 30, 46, "ffc060", 0.05)               # sun
    c.rect(0, 43, 64, 21, "8a2c7c")
    for y in range(45, 63, 3):
        c.line([(10 + (y * 5) % 7, y), (28 - (y * 3) % 6, y)], "f49a70")
    c.line([(40, 40), (40, 60)], "c03878", 2)           # legs
    c.line([(44, 40), (49, 48), (43, 51)], "c03878", 2)
    c.blob(29, 26, 56, 43, "f4489c")                    # body
    c.poly([(50, 32), (60, 38), (50, 41)], "d02c80")
    c.line([(32, 34), (27, 27), (30, 20), (35, 15), (32, 9)], "f4489c", 4)   # neck
    c.blob(25, 5, 36, 14, "fa60ac")
    c.poly([(26, 8), (19, 13), (22, 15), (28, 12)], "f8e8dc")
    c.poly([(21, 12), (19, 14), (21, 17), (24, 14)], "1c1018")
    c.rect(29, 8, 2, 2, "1c1018")
    return c


def orange():
    """A fox asleep in autumn leaves."""
    c = Canvas("orange", "c86a20", "8a3c14")
    for x in (7, 27, 50):
        c.rect(x, 0, 5, 44, "5a2c14")
    c.speckle(150, ["f0a030", "e07818", "d85a14", "f8c050"], (0, 0, 64, 22))
    c.rect(0, 43, 64, 21, "7a3c14")
    c.speckle(320, ["f0a030", "c85a14", "a84410", "e88820"], (0, 43, 64, 64))
    c.blob(12, 26, 56, 58, "e8741c")                    # curled body
    c.line([(52, 44), (44, 55), (28, 56)], "f08a28", 9)   # tail
    c.blob(18, 50, 31, 60, "fff0dc", 0.1)
    c.poly([(12, 37), (12, 22), (22, 31)], "d8641a")    # ears
    c.poly([(33, 37), (33, 22), (23, 31)], "d8641a")
    c.poly([(14, 33), (14, 26), (19, 31)], "3a1c10")
    c.poly([(31, 33), (31, 26), (26, 31)], "3a1c10")
    c.blob(10, 28, 36, 48, "f08428")                    # head
    c.poly([(14, 41), (31, 41), (23, 51)], "fff0dc")
    c.rect(21, 48, 4, 3, "20100c")
    c.line([(14, 38), (19, 39)], "20100c")              # closed eyes
    c.line([(27, 39), (32, 38)], "20100c")
    return c


def violet():
    """A lavender field at dusk."""
    c = Canvas("violet", "2c1c5c", "b07cd0")
    c.speckle(24, ["f0e8ff"], (3, 3, 61, 20))
    c.blob(43, 8, 53, 18, "f8f0d8", 0.05)
    c.poly([(0, 34), (18, 22), (36, 34)], "4c3480")
    c.poly([(24, 34), (48, 24), (64, 32), (64, 34)], "584090")
    c.rect(0, 34, 64, 30, "3a4a34")
    for k in range(-6, 7):                              # rows meeting at the horizon
        for t in range(30):
            f = t / 29
            x = 32 + k * (2 + 11 * f)
            w = 1 + int(5 * f)
            for dx in range(w):
                c.dot(x + dx - w // 2, 34 + t, c.rng.choice(["8c50d0", "a468e4", "7440b4", "bc88f0"]))
    c.rect(27, 28, 9, 7, "e8d8c0")                      # farmhouse
    c.poly([(25, 28), (31, 23), (38, 28)], "8a4a4a")
    c.rect(30, 30, 2, 2, "f8d050")
    return c


def brown():
    """Portrait of a distinguished bear."""
    c = Canvas("brown", "3c2614", "5a3a1e")
    c.blob(6, 42, 58, 80, "2c3a50", 0.25)               # coat
    c.poly([(24, 44), (40, 44), (32, 62)], "ece4d0")
    c.poly([(26, 46), (32, 49), (26, 53)], "a02828")    # bow tie
    c.poly([(38, 46), (32, 49), (38, 53)], "a02828")
    for x in (13, 40):
        c.blob(x, 9, x + 12, 21, "6e4422")
        c.blob(x + 3, 12, x + 9, 18, "b08050", 0)
    c.blob(13, 11, 51, 47, "8a5a2e")                    # head
    c.blob(22, 27, 42, 45, "c89a64", 0.2)               # muzzle
    c.blob(28, 28, 36, 34, "20140e", 0.2)
    c.line([(32, 34), (32, 38)], "20140e")
    c.line([(27, 39), (32, 39), (37, 39)], "20140e")
    c.eye(22, 22)
    c.eye(39, 22)
    c.draw.ellipse((35, 18, 45, 28), outline=rgb("e8c050"))   # monocle
    c.line([(45, 25), (48, 36), (46, 46)], "e8c050")
    return c


def pink():
    """An axolotl."""
    c = Canvas("pink", "5c9cac", "3c7488")
    c.rect(0, 53, 64, 11, "c8b088")
    for x in (6, 11, 54, 59):                           # water weeds
        c.line([(x, 56), (x + 2, 46), (x - 1, 36), (x + 1, 26)], "3c8a50", 2)
    c.blob(20, 36, 46, 62, "f0a0b4")                    # body
    for side in (-1, 1):                                # gills
        for y0, y1 in ((20, 10), (26, 22), (32, 34)):
            c.line([(32 + side * 15, y0), (32 + side * 25, y1)], "d84878", 3)
        c.line([(32 + side * 10, 50), (32 + side * 17, 56)], "e890a8", 4)
    c.blob(13, 13, 51, 41, "fab8c8", 0.2)               # head
    c.eye(20, 24)
    c.eye(42, 24)
    c.line([(26, 31), (29, 33), (35, 33), (38, 31)], "a04868")
    c.rect(17, 30, 4, 2, "f48ca8")
    c.rect(44, 30, 4, 2, "f48ca8")
    for x, y in ((15, 8), (47, 6), (50, 11)):
        c.draw.ellipse((x, y, x + 3, y + 3), outline=rgb("d0f0f8"))
    return c


def dark_grey():
    """A raccoon caught raiding a bin."""
    c = Canvas("dark_grey", "24262c", "3c4048")
    for y in range(6, 64, 8):                           # brick alley
        c.line([(0, y), (63, y)], "1c1e22")
        for x in range((y // 8 % 2) * 8, 64, 16):
            c.line([(x, y), (x, y + 8)], "1c1e22")
    c.blob(16, 27, 48, 60, "5a5e66")
    for x in (14, 38):
        c.blob(x, 7, x + 12, 20, "4a4e56")
        c.blob(x + 3, 10, x + 9, 17, "9498a0", 0)
    c.blob(12, 10, 52, 42, "787c84")                    # head
    c.poly([(13, 24), (28, 21), (29, 30), (17, 34)], "18191d")   # mask
    c.poly([(51, 24), (36, 21), (35, 30), (47, 34)], "18191d")
    c.blob(24, 26, 40, 41, "d8d8d4", 0.15)              # snout
    c.rect(29, 28, 6, 4, "101114")
    for x in (21, 38):
        c.blob(x, 23, x + 6, 29, "f4f4e8", 0)
        c.rect(x + 2, 25, 2, 2, "101114")
    c.line([(29, 36), (35, 36)], "303238")
    c.rect(8, 46, 48, 18, "8a9098")                     # bin
    c.rect(6, 44, 52, 4, "a8aeb6")
    for x in range(13, 56, 7):
        c.rect(x, 50, 2, 14, "6a7078")
    for x in (15, 41):                                  # paws on the rim
        c.blob(x, 41, x + 9, 49, "2a2c30", 0.2)
    c.poly([(26, 45), (31, 36), (38, 45)], "e0b040")    # a slice of pizza
    c.rect(26, 43, 13, 3, "b87030")
    c.rect(31, 40, 2, 2, "c03020")
    return c


def dark_green():
    """A crocodile dressed for the office."""
    c = Canvas("dark_green", "1c2c20", "0e1812")
    c.blob(8, 41, 56, 80, "2a2c34", 0.25)               # jacket
    c.poly([(23, 42), (41, 42), (32, 63)], "e8e8e4")
    c.poly([(30, 45), (34, 45), (36, 58), (32, 63), (28, 58)], "a83030")   # tie
    c.rect(24, 30, 16, 15, "2c6434")                    # neck
    for x in (17, 36):                                  # brow ridges
        c.blob(x, 6, x + 11, 19, "2e6c36")
    c.blob(15, 10, 49, 34, "35783c")                    # head
    c.blob(17, 23, 47, 43, "408a46")                    # snout
    for x in (20, 39):
        c.blob(x, 10, x + 5, 16, "e8d040", 0)
        c.rect(x + 2, 10, 1, 6, "101408")
    c.rect(26, 27, 3, 2, "16321a")                      # nostrils
    c.rect(35, 27, 3, 2, "16321a")
    c.line([(18, 35), (46, 35)], "16321a")
    for x in range(20, 45, 4):                          # teeth
        c.poly([(x, 36), (x + 2, 36), (x + 1, 38)], "f8f8ec")
    c.speckle(18, ["2a5e30"], (21, 17, 43, 25))
    return c


def noise_block(rng, w, h, base, spread):
    im = Image.new("RGB", (w, h))
    for y in range(h):
        for x in range(w):
            v = rng.randint(-spread, spread)
            im.putpixel((x, y), tuple(max(0, min(255, k + v)) for k in base))
    return im


def bedrock():
    """Fractured dark rock: cells around random points, with cracks between them.
    Distances wrap around, so the texture tiles."""
    rng = random.Random("bedrock")
    cells = [(rng.uniform(0, 16), rng.uniform(0, 16), rng.randint(44, 84)) for _ in range(11)]
    im = Image.new("RGB", (16, 16))
    for y in range(16):
        for x in range(16):
            near = sorted((math.hypot(min(abs(x - cx), 16 - abs(x - cx)),
                                      min(abs(y - cy), 16 - abs(y - cy))), v) for cx, cy, v in cells)
            crack = near[1][0] - near[0][0] < 0.7
            v = 20 + rng.randint(-3, 3) if crack else near[0][1] + rng.randint(-5, 5)
            im.putpixel((x, y), (v, v, v + 3))
    return im


def mushroom_award():
    """A basket of brown mushrooms, 32x32, in the dark frame the award icons share."""
    rng = random.Random("mushroom_award")
    im = noise_block(rng, 32, 32, (74, 116, 60), 7)
    d = ImageDraw.Draw(im)
    for x, y in ((5, 9), (19, 9), (12, 4)):
        d.rectangle((x + 3, y + 6, x + 5, y + 13), fill=rgb("e8d8b8"))      # stalk
        d.pieslice((x, y, x + 8, y + 12), 180, 360, fill=rgb("8a5228"))     # cap
        d.line((x + 2, y + 2, x + 3, y + 2), fill=rgb("c08a50"))
        d.line((x, y + 6, x + 8, y + 6), fill=rgb("5a3216"))
    d.polygon([(4, 18), (27, 18), (24, 28), (7, 28)], fill=rgb("b8843c"))   # basket
    for y in range(19, 28, 2):
        for x in range(6 + (y // 2) % 2 * 2, 26, 4):
            if im.getpixel((x, y)) == rgb("b8843c"):
                d.line((x, y, x + 1, y), fill=rgb("8a5c24"))
    d.line((3, 18, 28, 18), fill=rgb("d8a858"))
    d.rectangle((0, 0, 31, 31), outline=rgb("1e1c18"))
    return im.convert("RGBA")


def menu_icon(game):
    crystal = Image.open(os.path.join(game, "mods/MTG/default/textures/default_mese_crystal.png"))
    return crystal.convert("RGBA").resize((32, 32), Image.NEAREST)


def main(game):
    paintings = (white, grey, black, red, yellow, green, cyan, blue, magenta, orange,
                 violet, brown, pink, dark_grey, dark_green)
    for draw in paintings:
        path = "mods/MODULES/paintings/textures/paintings_%s.png" % draw.__name__
        draw().finish().save(os.path.join(game, path), optimize=True)
    for draw, path in (
            (bedrock, "mods/mesecraft_bedrock/textures/mesecraft_bedrock.png"),
            (mushroom_award, "mods/MODULES/awards/textures/awards_mushroom_lover.png")):
        draw().save(os.path.join(game, path), optimize=True)
    menu_icon(game).save(os.path.join(game, "menu/icon.png"), optimize=True)


if __name__ == "__main__":
    main(sys.argv[1])
