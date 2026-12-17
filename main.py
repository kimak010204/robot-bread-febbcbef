#!/usr/bin/env python3
"""A tiny proud robot holding up an enormous lopsided sourdough loaf.

Drawn entirely with Pillow shapes at 2x supersampling, then downscaled
to a square 1024x1024 PNG for smooth edges. Deterministic: the only
randomness (flour speckles) is seeded.
"""

import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

S = 2            # supersampling factor
W = 1024         # final size
OUT = W * S      # working canvas size

# ---------------------------------------------------------------- palette
INK = (74, 44, 28)            # warm dark-brown outline
WALL_TOP = (43, 72, 68)       # deep teal
WALL_MID = (96, 84, 58)       # warm olive-brown
WALL_BOT = (122, 78, 48)      # terracotta brown
FLOOR = (140, 92, 56)
FLOOR_DARK = (110, 68, 40)
GLOW = (255, 214, 150)
CREAM = (255, 246, 230)
ENAMEL = (250, 240, 222)
ENAMEL_SHADE = (232, 214, 188)
FACE = (38, 54, 58)
TEAL = (64, 138, 130)
SAGE = (140, 168, 128)
TERRA = (205, 105, 66)
LOAF = (196, 122, 50)
LOAF_LIGHT = (236, 172, 92)
LOAF_DARK = (152, 84, 34)
LOAF_PALE = (250, 226, 178)
PINK = (248, 150, 140)
WHITE = (255, 252, 246)


def sc(v):
    return v * S


def box(x0, y0, x1, y1):
    return [sc(x0), sc(y0), sc(x1), sc(y1)]


def pts(seq):
    return [(sc(x), sc(y)) for x, y in seq]


def chaikin(seq, iterations=3):
    """Corner-cutting smoothing for a closed polygon."""
    seq = list(seq)
    for _ in range(iterations):
        nxt = []
        n = len(seq)
        for i in range(n):
            x0, y0 = seq[i]
            x1, y1 = seq[(i + 1) % n]
            nxt.append((x0 * 0.75 + x1 * 0.25, y0 * 0.75 + y1 * 0.25))
            nxt.append((x0 * 0.25 + x1 * 0.75, y0 * 0.25 + y1 * 0.75))
        seq = nxt
    return seq


def curve(seq, samples=60):
    """Smooth open curve through control points (Catmull-Rom)."""
    p = [seq[0]] + list(seq) + [seq[-1]]
    out = []
    for i in range(len(p) - 3):
        p0, p1, p2, p3 = p[i], p[i + 1], p[i + 2], p[i + 3]
        steps = max(4, samples // (len(seq) - 1))
        for j in range(steps):
            t = j / steps
            t2, t3 = t * t, t * t * t
            x = 0.5 * ((2 * p1[0]) + (-p0[0] + p2[0]) * t
                       + (2 * p0[0] - 5 * p1[0] + 4 * p2[0] - p3[0]) * t2
                       + (-p0[0] + 3 * p1[0] - 3 * p2[0] + p3[0]) * t3)
            y = 0.5 * ((2 * p1[1]) + (-p0[1] + p2[1]) * t
                       + (2 * p0[1] - 5 * p1[1] + 4 * p2[1] - p3[1]) * t2
                       + (-p0[1] + 3 * p1[1] - 3 * p2[1] + p3[1]) * t3)
            out.append((x, y))
    out.append(seq[-1])
    return out


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def vertical_gradient(stops):
    """stops: list of (y_fraction, colour). Returns full-canvas image."""
    small = Image.new("RGB", (1, OUT))
    px = small.load()
    for y in range(OUT):
        f = y / OUT
        for k in range(len(stops) - 1):
            f0, c0 = stops[k]
            f1, c1 = stops[k + 1]
            if f0 <= f <= f1:
                px[0, y] = lerp(c0, c1, (f - f0) / max(1e-6, f1 - f0))
                break
        else:
            px[0, y] = stops[-1][1]
    return small.resize((OUT, OUT))


def blob(draw, cx, cy, rx, ry, fill, outline=None, width=0):
    draw.ellipse(box(cx - rx, cy - ry, cx + rx, cy + ry),
                 fill=fill, outline=outline, width=sc(width) if width else 1)


def thick_line(draw, seq, fill, width):
    # stamp circles along the curve: PIL line joints leave hairy notches
    path = curve(seq, samples=140)
    r = width / 2
    for x, y in path:
        blob(draw, x, y, r, r, fill)


def soft_layer():
    return Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))


def composite(base, layer, blur=0):
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(sc(blur)))
    base.alpha_composite(layer)


# ------------------------------------------------------------------- scene
def draw_background(img):
    d = ImageDraw.Draw(img, "RGBA")

    # warm glow halo behind the heroes (round window light)
    glow = soft_layer()
    gd = ImageDraw.Draw(glow)
    blob(gd, 512, 430, 400, 400, GLOW + (90,))
    blob(gd, 512, 430, 300, 300, GLOW + (90,))
    composite(img, glow, blur=60)
    d = ImageDraw.Draw(img, "RGBA")

    # tall arched window with warm panes, quietly behind the heroes;
    # an arch (not a circle) so the loaf never reads as a mushroom cap
    def arch(inset):
        x0, x1 = 236 + inset, 788 - inset
        top, bot = 62 + inset, 736 - inset
        r = (x1 - x0) / 2
        shape = [(x0, bot), (x0, top + r)]
        for i in range(25):
            a = math.pi - math.pi * i / 24
            shape.append((512 + r * math.cos(a), top + r - r * math.sin(a)))
        shape.append((x1, bot))
        return shape

    d.polygon(pts(arch(0)), fill=(88, 58, 40), outline=INK, width=sc(7))
    d.polygon(pts(arch(24)), fill=(255, 222, 164))
    shade = soft_layer()
    sd = ImageDraw.Draw(shade)
    blob(sd, 512, 210, 280, 190, (84, 128, 128, 175))
    blob(sd, 512, 620, 260, 170, (255, 160, 90, 115))
    mask = Image.new("L", (OUT, OUT), 0)
    ImageDraw.Draw(mask).polygon(pts(arch(24)), fill=255)
    shade.putalpha(Image.composite(shade.split()[3],
                                   Image.new("L", (OUT, OUT), 0), mask))
    composite(img, shade, blur=25)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts([(512, 92), (512, 712)]), fill=(96, 62, 42), width=sc(12))
    d.line(pts([(264, 452), (760, 452)]), fill=(96, 62, 42), width=sc(12))
    d.polygon(pts(arch(0)), outline=INK, width=sc(7))
    d.polygon(pts(arch(24)), outline=(96, 62, 42), width=sc(5))
    # sill
    d.rounded_rectangle(box(212, 728, 812, 756), radius=sc(12),
                        fill=(104, 68, 44), outline=INK, width=sc(5))

    # two small hanging pans, light enough to read as pans, at the edges
    for x in (112, 912):
        thick_line(d, [(x, 168), (x, 276)], (52, 42, 36), 15)
        blob(d, x, 330, 62, 54, (96, 108, 110), outline=INK, width=6)
        blob(d, x, 330, 45, 38, (70, 82, 84))
        blob(d, x - 18, 312, 16, 13, (185, 202, 200, 200))
        blob(d, x, 262, 9, 9, (52, 42, 36))

    # string of warm lights across the top
    for (x0, y0, x1, y1, sag) in ((-30, 40, 430, 10, 95),
                                  (594, 10, 1054, 40, 95)):
        wire = []
        for i in range(41):
            t = i / 40
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            wire.append((x, y))
        d.line(pts(wire), fill=(46, 36, 30), width=sc(4))
        for i in range(1, 8):
            t = i / 8
            x = x0 + (x1 - x0) * t
            y = y0 + (y1 - y0) * t + sag * 4 * t * (1 - t)
            halo = soft_layer()
            blob(ImageDraw.Draw(halo), x, y + 22, 30, 30, (255, 196, 110, 110))
            composite(img, halo, blur=14)
            d = ImageDraw.Draw(img, "RGBA")
            d.line(pts([(x, y), (x, y + 12)]), fill=(46, 36, 30), width=sc(4))
            blob(d, x, y + 24, 11, 13, (255, 214, 140), outline=INK, width=3)
            blob(d, x - 4, y + 19, 4, 5, WHITE)

    # floor + plank lines
    d.rectangle(box(0, 836, 1024, 1024), fill=FLOOR)
    d.rectangle(box(0, 836, 1024, 850), fill=FLOOR_DARK)
    for x in (60, 300, 540, 780, 980):
        d.line(pts([(x, 852), (x - 70, 1024)]), fill=FLOOR_DARK, width=sc(5))
    # woven rug under the robot
    blob(d, 512, 922, 300, 62, (168, 84, 62), outline=INK, width=5)
    blob(d, 512, 922, 238, 44, (196, 116, 78))
    blob(d, 512, 922, 168, 29, (222, 158, 104))

    # spilled flour sack, bottom-left: cinched neck, folded cuff
    sack = chaikin([(112, 968), (100, 892), (128, 848), (228, 848),
                    (254, 892), (246, 968)], 3)
    d.polygon(pts(sack), fill=(214, 188, 152), outline=INK, width=sc(6))
    blob(d, 178, 936, 62, 34, (196, 168, 130, 160))             # sack shading
    d.rounded_rectangle(box(120, 824, 236, 862), radius=sc(16),
                        fill=(232, 210, 174), outline=INK, width=sc(6))
    blob(d, 178, 826, 50, 17, WHITE, outline=INK, width=4)      # flour mound
    blob(d, 160, 816, 24, 12, WHITE)
    blob(d, 198, 818, 20, 10, WHITE)
    # wheat stamp on the sack
    thick_line(d, [(178, 944), (178, 892)], TERRA, 7)
    for dy in (0, 16, 32):
        thick_line(d, [(178, 936 - dy), (158, 920 - dy)], TERRA, 7)
        thick_line(d, [(178, 936 - dy), (198, 920 - dy)], TERRA, 7)
    for cx, cy, rx, ry in ((292, 958, 74, 16), (352, 978, 48, 11),
                           (250, 986, 40, 9)):
        blob(d, cx, cy, rx, ry, (255, 250, 240, 215))           # spilled flour

    # rolling pin resting on the floor, bottom-right
    thick_line(d, [(792, 952), (936, 916)], INK, 46)
    thick_line(d, [(792, 952), (936, 916)], (222, 178, 128), 34)
    thick_line(d, [(800, 942), (928, 908)], (244, 210, 164), 12)
    thick_line(d, [(762, 960), (792, 952)], TERRA, 17)
    thick_line(d, [(936, 916), (966, 908)], TERRA, 17)
    blob(d, 864, 924, 42, 10, (255, 250, 240, 190))             # flour on pin


def draw_loaf(img):
    """The enormous, hilariously lopsided loaf, sagging to the right."""
    d = ImageDraw.Draw(img, "RGBA")
    # tilted, sliding loaf: plump high left end, right end melting down
    shape = chaikin([
        (182, 318), (214, 226), (322, 148), (470, 112), (612, 138),
        (736, 206), (822, 316), (852, 448), (806, 548), (736, 540),
        (700, 462), (578, 452), (438, 436), (310, 420), (216, 392),
    ], 4)

    # soft drop shadow of the loaf on the window
    shadow = soft_layer()
    ImageDraw.Draw(shadow).polygon(
        pts([(x + 14, y + 26) for x, y in shape]), fill=(60, 34, 20, 110))
    composite(img, shadow, blur=18)
    d = ImageDraw.Draw(img, "RGBA")

    d.polygon(pts(shape), fill=LOAF, outline=INK, width=sc(8))

    # clip interior shading to the loaf silhouette
    mask = Image.new("L", (OUT, OUT), 0)
    ImageDraw.Draw(mask).polygon(pts(shape), fill=255)
    inner = soft_layer()
    idr = ImageDraw.Draw(inner)
    # golden top light
    blob(idr, 452, 196, 320, 124, LOAF_LIGHT + (235,))
    blob(idr, 384, 168, 205, 80, (250, 202, 128, 220))
    # deep toasted underside + the drooping right end
    blob(idr, 500, 472, 350, 92, LOAF_DARK + (215,))
    blob(idr, 800, 500, 92, 116, LOAF_DARK + (205,))
    blob(idr, 220, 382, 88, 74, LOAF_DARK + (150,))
    # warm rim light along the top edge
    thick_line(idr, [(238, 238), (344, 162), (496, 130), (648, 156),
                     (766, 232)], (255, 224, 160, 200), 15)
    inner.putalpha(Image.composite(inner.split()[3],
                                   Image.new("L", (OUT, OUT), 0), mask))
    composite(img, inner, blur=10)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(shape), outline=INK, width=sc(8))

    # the proud scored slash: one big pale ear, tapered at both ends,
    # angled downhill with the loaf's slide
    def slash(p0, p1, p2, w):
        path = curve([p0, p1, p2], samples=60)
        for i, (x, y) in enumerate(path):
            t = i / max(1, len(path) - 1)
            r = w * math.sin(math.pi * min(1.0, max(0.02, t))) ** 0.6
            blob(d, x, y + 7, r, r * 0.72, LOAF_DARK)
        for i, (x, y) in enumerate(path):
            t = i / max(1, len(path) - 1)
            r = w * 0.78 * math.sin(math.pi * min(1.0, max(0.02, t))) ** 0.6
            blob(d, x, y, r, r * 0.72, LOAF_PALE)
        for i, (x, y) in enumerate(path):
            t = i / max(1, len(path) - 1)
            r = w * 0.36 * math.sin(math.pi * t) ** 0.7
            if r > 1:
                blob(d, x, y - w * 0.22, r, r * 0.6, (255, 244, 214))

    slash((292, 272), (452, 196), (632, 196), 30)
    slash((646, 288), (734, 330), (796, 398), 21)
    slash((252, 348), (330, 318), (408, 316), 17)

    # flour dusting on the crust: sparse, soft, clustered on top
    rng = random.Random(20261217)
    dust = soft_layer()
    dd = ImageDraw.Draw(dust)
    for _ in range(120):
        x = rng.gauss(470, 200)
        y = rng.gauss(215, 62)
        if 210 < x < 830 and 120 < y < 380:
            r = rng.uniform(3.0, 9.0)
            blob(dd, x, y, r, r * 0.65, (255, 250, 238, rng.randint(45, 120)))
    dust.putalpha(Image.composite(dust.split()[3],
                                  Image.new("L", (OUT, OUT), 0), mask))
    composite(img, dust, blur=2)


def draw_robot(img):
    d = ImageDraw.Draw(img, "RGBA")

    # ground shadow
    shadow = soft_layer()
    blob(ImageDraw.Draw(shadow), 512, 918, 196, 34, (52, 30, 18, 150))
    composite(img, shadow, blur=12)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- arms first (behind body, reaching up to hold the loaf) ----
    for side, hand in ((-1, (338, 372)), (1, (668, 384))):
        shoulder = (512 + side * 104, 712)
        elbow = (512 + side * 176, 596)
        thick_line(d, [shoulder, elbow, hand], INK, 52)
        thick_line(d, [shoulder, elbow, hand], ENAMEL, 38)
        thick_line(d, [(shoulder[0] - side * 6, shoulder[1] - 8),
                       (elbow[0] - side * 6, elbow[1] - 8),
                       (hand[0] - side * 4, hand[1] + 6)],
                   WHITE, 13)
        # mitten hand pressed under the loaf, fingers splayed
        blob(d, hand[0], hand[1], 40, 34, ENAMEL, outline=INK, width=6)
        for fx in (-26, 0, 26):
            blob(d, hand[0] + fx, hand[1] - 30, 13, 20, ENAMEL,
                 outline=INK, width=5)
        blob(d, hand[0] - 12, hand[1] - 8, 20, 13, (255, 250, 240, 220))

    # ---- stubby legs + wide-planted tiptoe feet ----
    for side in (-1, 1):
        thick_line(d, [(512 + side * 66, 838), (512 + side * 96, 888)],
                   INK, 52)
        thick_line(d, [(512 + side * 66, 838), (512 + side * 96, 888)],
                   ENAMEL_SHADE, 39)
        # round shoe, toe pointing out, heel lifted on tiptoe
        blob(d, 512 + side * 118, 900, 60, 33, TERRA, outline=INK, width=6)
        blob(d, 512 + side * 118, 888, 50, 21, (232, 140, 96))
        blob(d, 512 + side * 100, 880, 21, 9, (255, 200, 164))

    # ---- plump enamel body, chest puffed with pride ----
    body = chaikin([(388, 706), (404, 634), (512, 600), (620, 634),
                    (636, 706), (626, 814), (560, 868), (464, 868),
                    (398, 814)], 4)
    d.polygon(pts(body), fill=ENAMEL, outline=INK, width=sc(8))
    shade = soft_layer()
    sd = ImageDraw.Draw(shade)
    blob(sd, 512, 876, 130, 70, ENAMEL_SHADE + (190,))
    blob(sd, 438, 700, 44, 110, (255, 255, 250, 200))
    mask = Image.new("L", (OUT, OUT), 0)
    ImageDraw.Draw(mask).polygon(pts(body), fill=255)
    shade.putalpha(Image.composite(shade.split()[3],
                                   Image.new("L", (OUT, OUT), 0), mask))
    composite(img, shade, blur=10)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon(pts(body), outline=INK, width=sc(8))

    # apron: sage bib with terracotta trim and a pocket
    apron = chaikin([(446, 722), (578, 722), (604, 814), (558, 864),
                     (466, 864), (420, 814)], 3)
    d.polygon(pts(apron), fill=SAGE, outline=INK, width=sc(6))
    thick_line(d, [(450, 734), (512, 748), (574, 734)], TERRA, 12)
    d.rounded_rectangle(box(478, 792, 546, 848), radius=sc(14),
                        fill=(118, 148, 108), outline=INK, width=sc(5))
    thick_line(d, [(478, 808), (512, 818), (546, 808)], TERRA, 8)
    # apron neck straps
    thick_line(d, [(460, 722), (476, 664)], TERRA, 13)
    thick_line(d, [(564, 722), (548, 664)], TERRA, 13)
    # chest light: a proud little lamp glowing above the apron
    blob(d, 512, 694, 20, 20, (255, 206, 110), outline=INK, width=5)
    blob(d, 505, 686, 7, 7, WHITE)

    # flour handprint slapped on the apron
    hp = soft_layer()
    hd = ImageDraw.Draw(hp)
    blob(hd, 452, 796, 19, 22, (255, 252, 244, 220))
    for dx, dy in ((-25, -30), (-9, -42), (8, -43), (23, -32), (31, -4)):
        blob(hd, 452 + dx, 796 + dy, 6.5, 17, (255, 252, 244, 220))
    composite(img, hp, blur=1.5)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- big round head ----
    blob(d, 512, 566, 138, 122, ENAMEL, outline=INK, width=8)
    # ear caps / antenna with a warm bulb
    for side in (-1, 1):
        blob(d, 512 + side * 140, 578, 26, 38, TEAL, outline=INK, width=6)
        blob(d, 512 + side * 140, 578, 12, 20, (140, 205, 196))
    # head sheen
    sheen = soft_layer()
    blob(ImageDraw.Draw(sheen), 448, 500, 62, 40, (255, 255, 252, 170))
    composite(img, sheen, blur=16)
    d = ImageDraw.Draw(img, "RGBA")

    # face screen
    d.rounded_rectangle(box(404, 482, 620, 656), radius=sc(78),
                        fill=FACE, outline=INK, width=sc(7))
    glass = soft_layer()
    gd = ImageDraw.Draw(glass)
    blob(gd, 466, 522, 92, 42, (170, 220, 214, 90))
    composite(img, glass, blur=18)
    d = ImageDraw.Draw(img, "RGBA")

    # rosy cheeks inside the screen
    for side in (-1, 1):
        cheek = soft_layer()
        blob(ImageDraw.Draw(cheek), 512 + side * 76, 606, 27, 17,
             PINK + (215,))
        composite(img, cheek, blur=6)
    d = ImageDraw.Draw(img, "RGBA")

    # big adoring eyes gazing UP at the loaf
    for side in (-1, 1):
        ex = 512 + side * 52
        blob(d, ex, 552, 34, 42, WHITE, outline=INK, width=5)
        blob(d, ex + side * 3, 532, 19, 24, (44, 34, 30))       # pupil up
        blob(d, ex + side * 3 - 7, 522, 7, 9, WHITE)            # sparkle
        blob(d, ex + side * 3 + 8, 542, 4, 5, (190, 225, 220))   # glint
        # raised earnest brow
        thick_line(d, [(ex - 30, 500), (ex, 486), (ex + 30, 500)],
                   (255, 226, 170), 9)

    # happy open smile with tongue
    d.pieslice(box(466, 578, 558, 662), start=8, end=172,
               fill=(120, 52, 44), outline=INK, width=sc(6))
    d.pieslice(box(484, 606, 540, 656), start=0, end=180, fill=PINK)
    thick_line(d, [(466, 600), (512, 616), (558, 600)], INK, 7)

    # flour smudge across one cheek of the screen + nose dab
    smudge = soft_layer()
    smd = ImageDraw.Draw(smudge)
    blob(smd, 602, 622, 24, 15, (255, 252, 244, 170))
    blob(smd, 512, 586, 11, 8, (255, 252, 244, 230))
    composite(img, smudge, blur=3)
    d = ImageDraw.Draw(img, "RGBA")

    # ---- tiny tilted chef hat, perched askew ----
    hat = Image.new("RGBA", (OUT, OUT), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hat)
    # puffy crown as one clean cloud silhouette
    crown = chaikin([(424, 472), (414, 432), (440, 402), (476, 394),
                     (496, 368), (540, 366), (562, 392), (598, 402),
                     (612, 436), (602, 472)], 3)
    hd.polygon(pts(crown), fill=WHITE, outline=INK, width=sc(6))
    hd.rounded_rectangle(box(452, 452, 574, 494), radius=sc(17),
                         fill=(246, 238, 224), outline=INK, width=sc(6))
    thick_line(hd, [(478, 464), (478, 482)], (214, 198, 172), 7)
    thick_line(hd, [(513, 464), (513, 482)], (214, 198, 172), 7)
    thick_line(hd, [(548, 464), (548, 482)], (214, 198, 172), 7)
    hat = hat.rotate(12, resample=Image.BICUBIC,
                     center=(sc(512), sc(470)))
    img.alpha_composite(hat)

    # flour dusting all over the robot: soft smudges on the face (clear
    # of eyes and smile), hat, shoulders and forearms, plus puffs where
    # the hands grip the loaf underside; flour-coloured RGB under zero
    # alpha so blurring does not bleed transparent black into grey fringes
    dust = Image.new("RGBA", (OUT, OUT), (255, 252, 244, 0))
    dd = ImageDraw.Draw(dust)
    for cx, cy, rx, ry, a in (
            (428, 590, 27, 18, 205), (596, 590, 27, 18, 205),   # cheeks
            (512, 496, 19, 10, 190),                            # forehead
            (448, 640, 21, 12, 185), (576, 640, 21, 12, 185),   # jaw
            (468, 404, 36, 19, 200), (548, 418, 29, 15, 190),   # hat crown
            (502, 374, 30, 15, 215), (428, 424, 20, 14, 210),   # hat edge spill
            (596, 432, 20, 14, 210),
            (474, 456, 30, 11, 195), (542, 474, 28, 11, 195),   # hat band
            (406, 666, 27, 19, 200), (618, 666, 27, 19, 200),   # shoulders
            (320, 502, 24, 36, 195), (692, 502, 24, 36, 195),   # forearms
            (336, 452, 22, 26, 190), (676, 458, 22, 26, 190),
            (304, 366, 23, 16, 215), (370, 356, 21, 15, 215),   # hand puffs
            (338, 340, 19, 13, 200), (634, 378, 23, 16, 215),
            (700, 368, 21, 15, 215), (668, 352, 19, 13, 200)):
        blob(dd, cx, cy, rx, ry, (255, 252, 244, a))
    composite(img, dust, blur=4)
    # sharper flour speckles so the dusting reads at a glance
    speck = Image.new("RGBA", (OUT, OUT), (255, 253, 247, 0))
    spd = ImageDraw.Draw(speck)
    for cx, cy, r in ((420, 578, 6), (440, 602, 5), (604, 578, 6),
                      (584, 604, 5), (504, 492, 5), (452, 398, 7),
                      (486, 414, 5), (556, 408, 6), (398, 656, 6),
                      (626, 656, 6), (314, 482, 6), (328, 528, 5),
                      (698, 482, 6), (684, 528, 5), (316, 350, 6),
                      (360, 344, 5), (646, 362, 6), (690, 356, 5)):
        blob(spd, cx, cy, r, r * 0.75, (255, 253, 247, 235))
    composite(img, speck, blur=1)


def draw_flour_air(img):
    """Little flour puffs drifting around the loaf and hands."""
    layer = soft_layer()
    d = ImageDraw.Draw(layer)
    puffs = [(258, 486, 24), (776, 560, 22), (720, 606, 14),
             (392, 540, 12), (642, 548, 12), (196, 392, 14), (862, 420, 13)]
    for cx, cy, r in puffs:
        for dx, dy, rr in ((0, 0, r), (-r * 0.7, r * 0.25, r * 0.65),
                           (r * 0.7, r * 0.25, r * 0.65),
                           (0, -r * 0.45, r * 0.6)):
            blob(d, cx + dx, cy + dy, rr, rr * 0.8, (255, 250, 240, 105))
    composite(img, layer, blur=7)

    # a few sparkles of pride
    d = ImageDraw.Draw(img, "RGBA")
    for cx, cy, r in ((238, 168, 17), (806, 150, 14), (880, 470, 12),
                      (150, 500, 12)):
        star = [(cx, cy - r), (cx + r * 0.28, cy - r * 0.28),
                (cx + r, cy), (cx + r * 0.28, cy + r * 0.28),
                (cx, cy + r), (cx - r * 0.28, cy + r * 0.28),
                (cx - r, cy), (cx - r * 0.28, cy - r * 0.28)]
        d.polygon(pts(star), fill=(255, 222, 150), outline=INK, width=sc(3))


def vignette(img):
    layer = soft_layer()
    d = ImageDraw.Draw(layer)
    d.rectangle([0, 0, OUT, OUT], fill=(30, 18, 12, 150))
    hole = Image.new("L", (OUT, OUT), 0)
    ImageDraw.Draw(hole).ellipse(box(-160, -140, 1184, 1120), fill=255)
    hole = hole.filter(ImageFilter.GaussianBlur(sc(90)))
    alpha = layer.split()[3].point(lambda a: a)
    from PIL import ImageChops
    layer.putalpha(ImageChops.subtract(alpha, hole.point(
        lambda v: int(v * 150 / 255))))
    img.alpha_composite(layer)


def render():
    img = vertical_gradient([(0.0, WALL_TOP), (0.55, WALL_MID),
                             (0.82, WALL_BOT), (1.0, FLOOR)])
    img = img.convert("RGBA")
    draw_background(img)
    draw_loaf(img)
    draw_robot(img)
    draw_flour_air(img)
    vignette(img)
    return img.convert("RGB").resize((W, W), Image.LANCZOS)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    render().save(os.path.join(out_dir, "entry.png"), optimize=True)


if __name__ == "__main__":
    main()
