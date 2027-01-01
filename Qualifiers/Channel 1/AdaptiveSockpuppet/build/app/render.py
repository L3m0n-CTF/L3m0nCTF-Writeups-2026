"""Seeded image renderer for AdaptiveSockpuppet.

Renders a neon venue sign seen through wet glass.  The place name exists ONLY
as pixels: no filename hint, no alt text, no caption, and PNG output carries no
EXIF/XMP at all.  Degradation (keystone skew, bloom, rain streaks, a specular
glare washing out part of a word, and a foreground occluder) is deliberate:
a human reads it in context, off-the-shelf OCR generally does not.
"""

import os
import random

from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 900, 520

FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
]

NEONS = [(255, 96, 120), (120, 200, 255), (255, 170, 70),
         (140, 255, 190), (215, 140, 255)]


def _font(size):
    for path in FONT_CANDIDATES:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _fit(text, target_w, hi=150):
    """Largest font size whose rendered width fits target_w."""
    lo = 18
    while lo < hi:
        mid = (lo + hi + 1) // 2
        f = _font(mid)
        if f.getbbox(text)[2] - f.getbbox(text)[0] <= target_w:
            lo = mid
        else:
            hi = mid - 1
    return _font(lo)


def _background(rng):
    bg = Image.new("RGB", (W, H), (7, 9, 16))
    dr = ImageDraw.Draw(bg)
    for y in range(H):                                    # vertical gradient
        t = y / H
        dr.line([(0, y), (W, y)],
                fill=(int(7 + 26 * t), int(9 + 22 * t), int(16 + 38 * t)))
    lights = Image.new("RGBA", (W, H), (0, 0, 0, 0))       # out-of-focus city lights
    ld = ImageDraw.Draw(lights)
    for _ in range(85):
        x, y = rng.randrange(W), rng.randrange(H)
        r = rng.randrange(5, 24)
        c = rng.choice(NEONS)
        ld.ellipse([x - r, y - r, x + r, y + r],
                   fill=c + (rng.randrange(35, 105),))
    lights = lights.filter(ImageFilter.GaussianBlur(8))
    return Image.alpha_composite(bg.convert("RGBA"), lights).convert("RGB")


def _neon_layer(lines, colour, rng):
    """RGBA layer holding the glowing sign text, keystoned and rotated."""
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(layer)
    y = int(H * 0.22)
    boxes = []
    for i, (text, frac) in enumerate(lines):
        f = _fit(text, int(W * frac))
        bb = f.getbbox(text)
        x = (W - (bb[2] - bb[0])) // 2 + rng.randrange(-14, 15)
        dr.text((x, y), text, font=f, fill=colour + (255,))
        boxes.append((x, y, x + bb[2] - bb[0], y + bb[3] - bb[1]))
        y += int((bb[3] - bb[1]) * 1.55) + 10

    glow = layer.filter(ImageFilter.GaussianBlur(16))
    mid = layer.filter(ImageFilter.GaussianBlur(5))
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    out = Image.alpha_composite(out, Image.blend(
        Image.new("RGBA", (W, H), (0, 0, 0, 0)), glow, 0.85))
    out = Image.alpha_composite(out, Image.blend(
        Image.new("RGBA", (W, H), (0, 0, 0, 0)), mid, 0.75))
    core = layer.copy()
    core.putalpha(core.split()[3].point(lambda a: int(a * 0.92)))
    out = Image.alpha_composite(out, core)

    # keystone (the sign is not square-on to the camera) + a little roll
    k = rng.randrange(26, 46)
    s = rng.randrange(8, 20)
    out = out.transform((W, H), Image.QUAD,
                        (k, s, -k // 2, H - s, W + k // 2, H + s, W - k, -s),
                        resample=Image.BICUBIC)
    out = out.rotate(rng.uniform(-8.5, -4.0) if rng.random() < 0.5
                     else rng.uniform(4.0, 8.5),
                     resample=Image.BICUBIC, expand=False)
    return out, boxes


def _rain(img, rng, n):
    streaks = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(streaks)
    for _ in range(n):
        x = rng.randrange(-30, W)
        y0 = rng.randrange(-40, H)
        ln = rng.randrange(40, 240)
        a = rng.randrange(20, 70)
        dr.line([(x, y0), (x + rng.randrange(-10, 11), y0 + ln)],
                fill=(200, 214, 232, a), width=rng.choice([1, 1, 2]))
    for _ in range(n // 3):                               # droplets
        x, y = rng.randrange(W), rng.randrange(H)
        r = rng.randrange(2, 7)
        dr.ellipse([x, y, x + r, y + int(r * 1.6)],
                   fill=(210, 224, 240, rng.randrange(35, 95)))
    streaks = streaks.filter(ImageFilter.GaussianBlur(0.7))
    return Image.alpha_composite(img.convert("RGBA"), streaks)


def _glare(img, rng, boxes, strength):
    """Specular smear across part of the first line of text."""
    x0, y0, x1, y1 = boxes[0]
    cw = (x1 - x0) / max(len(boxes), 1)
    gx = int(x0 + (x1 - x0) * rng.uniform(0.52, 0.72))
    gy = int((y0 + y1) / 2)
    rx, ry = int((x1 - x0) * 0.17), int((y1 - y0) * 0.95)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(g).ellipse([gx - rx, gy - ry, gx + rx, gy + ry],
                             fill=(255, 250, 235, int(255 * strength)))
    g = g.filter(ImageFilter.GaussianBlur(26))
    return Image.alpha_composite(img.convert("RGBA"), g)


def _occlude(img, rng, boxes):
    """A window mullion / pole crossing the lettering."""
    x0, _, x1, _ = boxes[0]
    bx = int(x0 + (x1 - x0) * rng.uniform(0.18, 0.34))
    w = rng.randrange(16, 26)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)
    dr.polygon([(bx, 0), (bx + w, 0), (bx + w + 14, H), (bx + 14, H)],
               fill=(10, 12, 18, 238))
    dr.line([(bx + w + 1, 0), (bx + w + 15, H)], fill=(60, 68, 82, 200), width=2)
    ov = ov.filter(ImageFilter.GaussianBlur(1.2))
    return Image.alpha_composite(img.convert("RGBA"), ov)


def _wobble(img, rng, amp):
    """Per-row horizontal displacement: water running down the glass.

    Cheap for a human eye to compensate for, poison for line-based OCR
    segmentation because no text baseline stays straight.
    """
    import math
    src = img.convert("RGB")
    out = Image.new("RGB", (W, H))
    ph = rng.uniform(0, 6.28)
    per = rng.uniform(38.0, 72.0)
    for y in range(H):
        dx = int(round(amp * math.sin(ph + y / per)
                       + rng.uniform(-amp * 0.35, amp * 0.35)))
        row = src.crop((0, y, W, y + 1))
        out.paste(row, (dx, y))
        if dx > 0:
            out.paste(row.crop((W - dx, 0, W, 1)), (0, y))
        elif dx < 0:
            out.paste(row.crop((0, 0, -dx, 1)), (W + dx, y))
    return out


def _reflection(img, sign, rng):
    refl = sign.transpose(Image.FLIP_TOP_BOTTOM)
    refl = refl.filter(ImageFilter.GaussianBlur(4.5))
    refl.putalpha(refl.split()[3].point(lambda a: int(a * 0.30)))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.paste(refl, (rng.randrange(-16, 17), int(H * 0.42)), refl)
    return Image.alpha_composite(img.convert("RGBA"), canvas)


def render_sign(path, place, venue, rng_hex, hard=True):
    rng = random.Random(int(rng_hex, 16))
    colour = NEONS[int(rng_hex[-1], 16) % len(NEONS)]

    bg = _background(rng)
    sign, boxes = _neon_layer([(place, 0.74), (venue, 0.34)], colour, rng)

    img = Image.alpha_composite(bg.convert("RGBA"), sign)
    img = _reflection(img, sign, rng)
    img = _rain(img, rng, 260 if hard else 120)
    if hard:
        img = _occlude(img, rng, boxes)
        img = _glare(img, rng, boxes, 0.80)
    else:
        img = _glare(img, rng, boxes, 0.34)

    img = img.convert("RGB")
    if hard:                                              # resample + wet spread
        img = _wobble(img, rng, 5)
        img = img.resize((W // 2, H // 2), Image.BILINEAR) \
                 .resize((W, H), Image.BICUBIC)
        img = img.filter(ImageFilter.GaussianBlur(0.6))
        img = img.effect_spread(2)
    else:
        img = img.filter(ImageFilter.GaussianBlur(0.35))

    px = img.load()                                       # sensor noise
    amp = 16 if hard else 9
    for y in range(0, H, 1):
        for x in range(0, W, 2):
            n = rng.randrange(-amp, amp + 1)
            r, g, b = px[x, y]
            px[x, y] = (max(0, min(255, r + n)), max(0, min(255, g + n)),
                        max(0, min(255, b + n)))

    # PNG written from scratch -> no EXIF/XMP/IPTC of any kind.
    img.save(path, "PNG", optimize=True)


def render_avatar(path, rng_hex):
    rng = random.Random(int(rng_hex, 16))
    n, cell = 5, 24
    size = n * cell
    im = Image.new("RGB", (size, size), (18, 20, 28))
    dr = ImageDraw.Draw(im)
    c = rng.choice(NEONS)
    for gy in range(n):
        for gx in range((n + 1) // 2):
            if rng.random() < 0.5:
                continue
            for x in (gx, n - 1 - gx):
                dr.rectangle([x * cell, gy * cell, (x + 1) * cell, (gy + 1) * cell],
                             fill=tuple(int(v * rng.uniform(0.45, 1.0)) for v in c))
    im.filter(ImageFilter.GaussianBlur(0.4)).save(path, "PNG", optimize=True)
