#!/usr/bin/env python3
"""Draw a box model as a picture, to check its shape without starting the game.

Every texel is drawn as a small polygon, farthest first. That is slow for big
scenes but simple, and needs nothing except Pillow.
"""
import math

from PIL import Image, ImageDraw

from boxmodel import IDENTITY, add, cross, dot, qmul


def turn(q, v):
    """Rotate a vector by a quaternion."""
    w, axis = q[0], q[1:]
    t = tuple(2 * k for k in cross(axis, v))
    return add(add(v, t, w), cross(axis, t))


def pose(bone, anim, t):
    """The bone's rotation and joint position, following its parents."""
    motion = bone.motion.get(anim)
    q = qmul(bone.rest, motion(t) if motion else IDENTITY)
    if bone.parent is None:
        return q, bone.pivot
    pq, pp = pose(bone.parent, anim, t)
    return qmul(pq, q), add(pp, turn(pq, add(bone.pivot, bone.parent.pivot, -1)))


def draw(model, size=(300, 260), zoom=8, yaw=35, pitch=18, anim="stand", t=0.0, centre=None, texture=None):
    """Return a picture of the model seen from the front and a little above."""
    skin = (texture or model.texture()).load()
    spots = model._pack()
    a, b = math.radians(yaw), math.radians(pitch)
    right = (math.cos(a), 0, -math.sin(a))
    back = (math.sin(a) * math.cos(b), math.sin(b), math.cos(a) * math.cos(b))
    up = cross(back, right)
    light = (0.35, 0.85, 0.4)
    polygons = []
    for box in model.boxes:
        q, joint = pose(box.bone, anim, t)
        for n, r, u, corners, (u0, v0), fw, fh in box.faces(*spots[id(box)]):
            normal = turn(q, n)
            if dot(normal, back) <= 0:
                continue
            bright = 0.62 + 0.38 * max(0.0, dot(normal, light))
            for y in range(fh):
                for x in range(fw):
                    c = skin[u0 + x, v0 + y]
                    if c[3] < 128:
                        continue
                    quad = []
                    for dx, dy in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        p = add(add(corners[0], r, x + dx), u, -(y + dy))
                        quad.append(add(joint, turn(q, add(p, box.bone.pivot, -1))))
                    depth = sum(dot(p, back) for p in quad)
                    polygons.append((depth, quad, tuple(int(k * bright) for k in c[:3])))
    polygons.sort(key=lambda item: item[0])
    if centre is None:
        points = [p for _, quad, _ in polygons for p in quad]
        centre = tuple((min(p[i] for p in points) + max(p[i] for p in points)) / 2 for i in range(3))
    img = Image.new("RGB", size, (176, 196, 210))
    pen = ImageDraw.Draw(img)
    for _, quad, colour in polygons:
        flat = [(size[0] / 2 + dot(add(p, centre, -1), right) * zoom,
                 size[1] / 2 - dot(add(p, centre, -1), up) * zoom) for p in quad]
        pen.polygon(flat, fill=colour, outline=colour)
    return img
