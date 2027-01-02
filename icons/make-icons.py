#!/usr/bin/env python3
"""Generate SuTemp PWA icons (192/512/180) from the site logo motif:
blue->purple gradient + white envelope. Run: python3 make-icons.py
Requires Pillow. Output PNGs sit next to this script."""
import os
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
S = 1024  # supersample canvas

def lerp(a, b, t):
    return tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))

def render():
    top, bot = (0, 122, 255), (175, 82, 222)  # #007aff -> #af52de (logo gradient)
    img = Image.new("RGB", (S, S))
    px = img.load()
    for y in range(S):
        for x in range(0, S, 4):
            c = lerp(top, bot, (x + y) / (2 * S))
            for dx in range(4):
                px[x + dx, y] = c
    d = ImageDraw.Draw(img)
    # envelope within maskable safe zone (center 80%)
    x0, y0, x1, y1 = 0.17 * S, 0.27 * S, 0.83 * S, 0.73 * S
    w = int(0.045 * S)
    d.rounded_rectangle([x0, y0, x1, y1], radius=0.07 * S, outline=(255, 255, 255), width=w)
    # flap
    d.line([(x0 + w, y0 + 0.03 * S), (S / 2, 0.565 * S), (x1 - w, y0 + 0.03 * S)],
           fill=(255, 255, 255), width=w, joint="curve")
    for cx, cy in [(x0 + w, y0 + 0.03 * S), (S / 2, 0.565 * S), (x1 - w, y0 + 0.03 * S)]:
        r = w / 2
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255))
    return img

base = render()
for name, size in [("icon-192.png", 192), ("icon-512.png", 512),
                   ("icon-maskable-512.png", 512), ("apple-touch-icon.png", 180)]:
    base.resize((size, size), Image.LANCZOS).save(os.path.join(HERE, name), optimize=True)
    print(name, size)
