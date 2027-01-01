#!/usr/bin/env python3
"""CompoundPanel renderer — seeded composite image with board + gauge + sign."""

import os, hashlib, random, math
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SEED = os.environ.get('INSTANCE_SEED', 'test_default_seed')
OUTPUT_DIR = os.environ.get('OUTPUT_DIR', '/usr/share/nginx/html')
W, H = 1000, 700

FONT_PATHS = [
    '/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf',
    '/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf',
    'C:/Windows/Fonts/consolab.ttf',
    'C:/Windows/Fonts/consola.ttf',
    'C:/Windows/Fonts/arialbd.ttf',
    'C:/Windows/Fonts/arial.ttf',
]
_FONT_CACHE = {}

def get_font(size):
    if size not in _FONT_CACHE:
        for p in FONT_PATHS:
            if os.path.exists(p):
                _FONT_CACHE[size] = ImageFont.truetype(p, size)
                break
        if size not in _FONT_CACHE:
            _FONT_CACHE[size] = ImageFont.load_default()
    return _FONT_CACHE[size]

def derive(label, length=16):
    return hashlib.sha256(f"{SEED}:{label}".encode()).hexdigest()[:length]

def seeded_rng(label):
    return random.Random(derive(label, 16))

# Real world station addresses for OSINT lookup
STATIONS = [
    {"name": "GRAND CENTRAL", "address": "89 E 42ND ST", "code": "GRA"},
    {"name": "PENN STATION", "address": "7TH AVE & W 32ND ST", "code": "PEN"},
    {"name": "UNION STATION", "address": "50 MASSACHUSETTS AVE", "code": "UNI"},
    {"name": "KINGS CROSS", "address": "EUSTON RD N1 9AL", "code": "KIN"},
    {"name": "GARE DU NORD", "address": "18 RUE DE DUNKERQUE", "code": "GAR"},
]

board_digits = ''.join(str(int(c, 16) % 10) for c in derive('board', 8))
gauge_val = int(derive('gauge', 1), 16) % 10
station_idx = int(derive('station', 2), 16) % len(STATIONS)
station_entry = STATIONS[station_idx]
station = station_entry["name"]
station_address = station_entry["address"]
station_code = station_entry["code"]

# Live row is Row 0 (Top row), target feed slot is randomized (0..5 -> A..F)
active_row = 0
target_slot = int(derive('target_slot', 1), 16) % 6
target_feed = chr(ord('A') + target_slot)

DEFAULT_FLAG = 'L3m0n{eeb25137b39a774fbc86bff6d1a743ee}'
FLAG_PREFIX = os.environ.get('FLAG_PREFIX', 'L3m0n')
FLAG = os.environ.get('FLAG') or DEFAULT_FLAG


def add_noise(img, intensity=25):
    pixels = img.load()
    w, h = img.size
    rng = seeded_rng('noise')
    for x in range(w):
        for y in range(h):
            if rng.random() < 0.04:
                n = rng.randint(-intensity, intensity)
                r, g, b = pixels[x, y]
                pixels[x, y] = (max(0, min(255, r + n)),
                                max(0, min(255, g + n)),
                                max(0, min(255, b + n)))
    return img


def add_glare(img):
    draw = ImageDraw.Draw(img, 'RGBA')
    w, h = img.size
    rng = seeded_rng('glare')
    for _ in range(3):
        x0 = rng.randint(-w // 3, w // 3)
        y0 = rng.randint(0, h // 2)
        length = 45 + rng.randint(0, 20)
        for i in range(length):
            alpha = max(0, int(18 * (1 - abs(i - length // 2) / (length // 2))))
            x = x0 + i
            y = y0 + i
            if 0 <= x < w and 0 <= y < h:
                draw.line([(x, y), (x + length, y + length)],
                          fill=(255, 255, 255, alpha), width=3)
    return img


def add_vignette(img):
    draw = ImageDraw.Draw(img, 'RGBA')
    w, h = img.size
    r = max(w, h) // 2
    for radius in range(r, 0, -max(r // 35, 1)):
        a = max(0, int(25 * (1 - radius / r)))
        draw.ellipse([w // 2 - radius, h // 2 - radius,
                       w // 2 + radius, h // 2 + radius],
                      outline=(0, 0, 0, a), width=2)
    return img


def render_board(width, height, rng, is_live=False, active_r=1, digits=None):
    if digits is None:
        digits = board_digits
    img = Image.new('RGB', (width, height), (16, 16, 24))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width - 1, height - 1], outline=(50, 50, 65), width=3)
    draw.rectangle([3, 3, width - 4, height - 4], outline=(30, 30, 42), width=1)

    ft = get_font(17)
    draw.text((width // 2 - 55, 8), "DEPARTURE BOARD", fill=(150, 150, 175), font=ft)

    cell_w, cell_h = 62, 76
    gap_x, gap_y = 10, 14
    rx = (width - (8 * cell_w + 7 * gap_x)) // 2
    ry = 45

    for row in range(3):
        y = ry + row * (cell_h + gap_y)
        row_is_target = is_live and (row == active_r)
        is_highlighted = (row == 0)  # 1st row of every feed is highlighted identically
        row_rng = random.Random(rng.randint(0, 1000000) + row * 997)
        for col in range(8):
            x = rx + col * (cell_w + gap_x)
            digit = int(digits[col]) if row_is_target else row_rng.randint(0, 9)

            bg = (26, 28, 40) if not is_highlighted else (36, 40, 65)
            border = (60, 60, 78) if not is_highlighted else (78, 78, 108)
            draw.rectangle([x, y, x + cell_w, y + cell_h], fill=bg, outline=border, width=1)

            mid_y = y + cell_h // 2
            draw.line([x + 4, mid_y, x + cell_w - 4, mid_y], fill=(48, 48, 62), width=2)

            dc = (205, 210, 222) if not is_highlighted else (228, 232, 255)
            fd = get_font(38)
            draw.text((x + 14, y + 6), str(digit), fill=dc, font=fd)
            draw.text((x + 14, mid_y + 6), str(digit), fill=dc, font=fd)

        if row_is_target:
            draw.text((rx - 26, y + cell_h // 2 - 10), ">>", fill=(80, 220, 80), font=get_font(16))

    draw.text((width // 2 - 70, height - 18), "FLIGHT INFORMATION SYSTEM",
              fill=(80, 80, 105), font=get_font(11))
    return img


def render_gauge(width, height, rng, g_val=None):
    if g_val is None:
        g_val = gauge_val
    img = Image.new('RGB', (width, height), (16, 16, 24))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width - 1, height - 1], outline=(50, 50, 65), width=3)
    draw.text((width // 2 - 24, 8), "GAUGE", fill=(150, 150, 175), font=get_font(14))

    cx, cy = width // 2, height - 50
    radius = min(width, height) // 2 - 15

    for a in range(210, 331, 2):
        rad = math.radians(a)
        x1 = cx + (radius - 2) * math.cos(rad)
        y1 = cy + (radius - 2) * math.sin(rad)
        x2 = cx + radius * math.cos(rad)
        y2 = cy + radius * math.sin(rad)
        draw.line([(x1, y1), (x2, y2)], fill=(110, 110, 135), width=1)

    for i in range(10):
        a = 210 + i * 120 / 9
        rad = math.radians(a)
        ir, or_ = radius - 16, radius - 5
        draw.line([(cx + ir * math.cos(rad), cy + ir * math.sin(rad)),
                    (cx + or_ * math.cos(rad), cy + or_ * math.sin(rad))],
                   fill=(195, 195, 218), width=2)

    na = 210 + g_val * 120 / 9
    nrad = math.radians(na)
    nl = radius - 8
    draw.line([(cx, cy), (cx + nl * math.cos(nrad), cy + nl * math.sin(nrad))],
              fill=(220, 35, 35), width=4)
    draw.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=(220, 35, 35))
    draw.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=(255, 255, 255))

    return img


def render_sign(width, height, rng, address_text):
    img = Image.new('RGB', (width, height), (16, 16, 24))
    draw = ImageDraw.Draw(img)

    draw.rectangle([0, 0, width - 1, height - 1], outline=(50, 50, 65), width=3)

    sm = 12
    draw.rectangle([sm, sm, width - sm - 1, height - sm - 1], fill=(10, 45, 28))

    fs = get_font(20)
    tw = draw.textlength(address_text, font=fs)
    draw.text(((width - tw) // 2, height // 2 - 20), address_text,
              fill=(235, 235, 250), font=fs)

    draw.text((width // 2 - 45, height // 2 + 16), "TERMINAL // OSINT",
              fill=(170, 195, 170), font=get_font(12))

    glass = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass)
    for i in range(3):
        yo = 8 + i * (height // 3)
        for x in range(0, width, 3):
            a = max(0, int(25 * (0.5 + 0.5 * math.sin(x * 0.06 + i * 2.1))))
            if a > 2:
                gd.line([(x, yo), (x + 35, yo + 18)], fill=(255, 255, 255, a), width=2)
    img = Image.alpha_composite(img.convert('RGBA'), glass).convert('RGB')

    return img


def render_target():
    rng = seeded_rng('composite')
    canvas = Image.new('RGB', (W, H), (13, 13, 20))

    board = render_board(700, 380, rng, is_live=True, active_r=active_row, digits=board_digits)
    gauge = render_gauge(260, 280, rng, g_val=gauge_val)
    sign = render_sign(400, 280, rng, station_address)

    canvas.paste(board, (20, 20))
    canvas.paste(gauge, (20, 420))
    canvas.paste(sign, (300, 420))

    canvas = add_noise(canvas)
    canvas = add_glare(canvas)
    canvas = add_vignette(canvas)
    canvas = canvas.filter(ImageFilter.GaussianBlur(radius=0.6))
    canvas = canvas.rotate(1.8, expand=False, fillcolor=(13, 13, 20))

    return canvas


def render_decoy(alt_seed):
    d_rng = random.Random(alt_seed)
    d_board = ''.join(str(d_rng.randint(0, 9)) for _ in range(8))
    d_gauge = d_rng.randint(0, 9)
    d_st_idx = d_rng.randint(0, len(STATIONS) - 1)
    d_address = STATIONS[d_st_idx]["address"]

    rng = random.Random(f"{alt_seed}:composite")
    canvas = Image.new('RGB', (W, H), (13, 13, 20))

    board = render_board(700, 380, rng, is_live=False, active_r=0, digits=d_board)
    gauge = render_gauge(260, 280, rng, g_val=d_gauge)
    sign = render_sign(400, 280, rng, d_address)

    canvas.paste(board, (20, 20))
    canvas.paste(gauge, (20, 420))
    canvas.paste(sign, (300, 420))

    canvas = add_noise(canvas)
    canvas = add_glare(canvas)
    canvas = add_vignette(canvas)
    canvas = canvas.filter(ImageFilter.GaussianBlur(radius=0.6))
    canvas = canvas.rotate(1.8, expand=False, fillcolor=(13, 13, 20))

    return canvas


if __name__ == '__main__':
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    feed_letters = ['a', 'b', 'c', 'd', 'e', 'f']
    print(f"[render] Target Feed: FEED {target_feed} (slot {target_slot}), Active Row={active_row}")
    print(f"[render] board_digits={board_digits} gauge_val={gauge_val} station={station} address={station_address} station_code={station_code}")
    print(f"[render] FLAG={FLAG}")

    for i, letter in enumerate(feed_letters):
        feed_path = os.path.join(OUTPUT_DIR, f'feed_{letter}.jpg')
        if i == target_slot:
            render_target().save(feed_path, 'JPEG', quality=82)
            print(f"[render] Saved TARGET as {feed_path}")
        else:
            dseed = derive(f'decoy_{i}_{letter}', 16)
            render_decoy(dseed).save(feed_path, 'JPEG', quality=82)
            print(f"[render] Saved DECOY as {feed_path}")

    flags_dir = os.environ.get('FLAGS_DIR', '/flags' if os.path.isdir('/flags') else os.path.dirname(OUTPUT_DIR))
    comp_path = os.path.join(flags_dir, '.components')
    try:
        with open(comp_path, 'w') as f:
            f.write(f"target_feed=FEED {target_feed}\n")
            f.write(f"active_row={active_row}\n")
            f.write(f"board_digits={board_digits}\n")
            f.write(f"gauge_val={gauge_val}\n")
            f.write(f"station={station}\n")
            f.write(f"station_address={station_address}\n")
            f.write(f"station_code={station_code}\n")
            f.write(f"FLAG={FLAG}\n")
        print(f"[render] Wrote .components to {comp_path}")
    except Exception as e:
        print(f"[render] Note: could not write .components: {e}")
    print(f"[render] DONE")
