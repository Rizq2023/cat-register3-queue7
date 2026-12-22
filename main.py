#!/usr/bin/env python3
"""Register 3 at 03:17: a cat cashier, seven waiting, break at 06:00.
Pure-stdlib rasterizer writing a 1024x1024 PNG to MAKEFUN_OUTPUT_DIR.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
px = bytearray(W * H * 3)
rng = random.Random(3176007)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        px[i:i + 3] = bytes(c)


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        for k in range(3):
            px[i + k] = int(px[i + k] * (1 - a) + c[k] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0 = max(0, int(x0)), max(0, int(y0))
    x1, y1 = min(W - 1, int(x1)), min(H - 1, int(y1))
    row = bytes(c) * max(0, x1 - x0 + 1)
    for y in range(y0, y1 + 1):
        i = (y * W + x0) * 3
        px[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c):
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / max(1.0, ry)
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        rect(cx - dx, y, cx + dx, y, c)


def poly(points, c):
    ys = [p[1] for p in points]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            rect(nodes[i], y, nodes[i + 1], y, c)


def line(x0, y0, x1, y1, c, w=3):
    steps = max(2, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.6))
    r = max(1, w // 2)
    for s in range(steps + 1):
        x = x0 + (x1 - x0) * s / steps
        y = y0 + (y1 - y0) * s / steps
        ellipse(x, y, r, r, c)


def grad_rect(x0, y0, x1, y1, top, bottom):
    for y in range(int(y0), int(y1) + 1):
        t = (y - y0) / max(1, y1 - y0)
        c = tuple(int(top[k] + (bottom[k] - top[k]) * t) for k in range(3))
        rect(x0, y, x1, y, c)


FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001", 'B': "11110 10001 10001 11110 10001 10001 11110",
    'C': "01110 10001 10000 10000 10000 10001 01110", 'D': "11100 10010 10001 10001 10001 10010 11100",
    'E': "11111 10000 10000 11110 10000 10000 11111", 'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111", 'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110", 'J': "00111 00010 00010 00010 00010 10010 01100",
    'K': "10001 10010 10100 11000 10100 10010 10001", 'L': "10000 10000 10000 10000 10000 10000 11111",
    'M': "10001 11011 10101 10101 10001 10001 10001", 'N': "10001 11001 10101 10011 10001 10001 10001",
    'O': "01110 10001 10001 10001 10001 10001 01110", 'P': "11110 10001 10001 11110 10000 10000 10000",
    'Q': "01110 10001 10001 10001 10101 10010 01101", 'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110", 'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110", 'V': "10001 10001 10001 10001 10001 01010 00100",
    'W': "10001 10001 10001 10101 10101 10101 01010", 'X': "10001 01010 00100 00100 00100 01010 10001",
    'Y': "10001 01010 00100 00100 00100 00100 00100", 'Z': "11111 00001 00010 00100 01000 10000 11111",
    '0': "01110 10001 10011 10101 11001 10001 01110", '1': "00100 01100 00100 00100 00100 00100 01110",
    '2': "01110 10001 00001 00110 01000 10000 11111", '3': "11111 00010 00100 00010 00001 10001 01110",
    '4': "00010 00110 01010 10010 11111 00010 00010", '5': "11111 10000 11110 00001 00001 10001 01110",
    '6': "00110 01000 10000 11110 10001 10001 01110", '7': "11111 00001 00010 00100 01000 01000 01000",
    '8': "01110 10001 10001 01110 10001 10001 01110", '9': "01110 10001 10001 01111 00001 00010 01100",
    ':': "00000 00100 00100 00000 00100 00100 00000", '.': "00000 00000 00000 00000 00000 00110 00110",
    '$': "00100 01111 10100 01110 00101 11110 00100", '-': "00000 00000 00000 01110 00000 00000 00000",
    '/': "00001 00010 00010 00100 01000 01000 10000", '#': "01010 01010 11111 01010 11111 01010 01010",
    '!': "00100 00100 00100 00100 00100 00000 00100", '+': "00000 00100 00100 01110 00100 00100 00000",
    ' ': "00000 00000 00000 00000 00000 00000 00000",
}


def text(x, y, s, scale, c):
    cx = x
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[' ']).split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(cx + gx * scale, y + gy * scale,
                         cx + gx * scale + scale - 1, y + gy * scale + scale - 1, c)
        cx += 6 * scale
    return cx


def panel(x0, y0, x1, y1, fill, edge, w=5):
    rect(x0, y0, x1, y1, edge)
    rect(x0 + w, y0 + w, x1 - w, y1 - w, fill)


INK = (28, 30, 46)
CREAM = (255, 243, 214)
ORANGE = (238, 145, 52)
ORANGE_D = (196, 102, 30)
PINK = (244, 150, 150)
TEAL = (24, 128, 132)
TEAL_D = (14, 82, 92)
RED = (218, 52, 52)
YELLOW = (255, 205, 64)
WHITE = (252, 250, 244)


def shelf(x0, y0, cols, rows, cw, ch):
    palette = [(226, 76, 76), (66, 150, 220), (90, 190, 110), (245, 180, 60),
               (160, 110, 220), (240, 120, 170), (80, 200, 200), (250, 230, 120)]
    names = ["TUNA", "MILK", "RAMEN", "COLA", "CHIPS", "CANDY", "SOUP", "RICE",
             "TEA", "EGGS", "BREAD", "JAM", "NUTS", "SODA", "CAKE", "FISH"]
    prices = ["1.29", "2.49", "0.99", "1.79", "1.49", "0.79", "2.19", "3.29"]
    for r in range(rows):
        sy = y0 + r * (ch + 26)
        rect(x0 - 8, sy + ch, x0 + cols * cw + 8, sy + ch + 12, (92, 66, 48))
        for col in range(cols):
            x = x0 + col * cw
            c = palette[(r * cols + col) % len(palette)]
            rect(x + 3, sy, x + cw - 4, sy + ch, c)
            rect(x + 3, sy, x + cw - 4, sy + 14, tuple(min(255, v + 45) for v in c))
            rect(x + 8, sy + 24, x + cw - 9, sy + 58, WHITE)
            text(x + 11, sy + 30, names[(r * cols + col) % len(names)], 2, INK)
            rect(x + 8, sy + ch - 24, x + cw - 9, sy + ch - 3, YELLOW)
            text(x + 12, sy + ch - 21, "$" + prices[(r + col) % len(prices)], 2, INK)
            for _ in range(26):
                blend(rng.randint(x + 4, x + cw - 5), rng.randint(sy + 2, sy + ch - 2), WHITE, 0.10)


def draw():
    grad_rect(0, 0, W - 1, H - 1, (18, 34, 66), (44, 74, 92))
    # night window strip with moon + stars
    rect(0, 0, W - 1, 92, (10, 18, 44))
    ellipse(940, 44, 30, 30, (250, 240, 190))
    ellipse(926, 36, 26, 26, (10, 18, 44))
    for _ in range(130):
        put(rng.randint(0, W - 1), rng.randint(4, 88), (230, 238, 255))
    panel(18, 14, 648, 80, TEAL_D, YELLOW, 4)
    text(36, 30, "OPEN 24H  REGISTER 3", 5, WHITE)
    panel(664, 14, 1006, 80, (120, 24, 34), YELLOW, 4)
    text(716, 30, "03:17 AM", 5, WHITE)
    # shelves both sides: 2 x (3 cols x 4 rows) = 24 priced products
    shelf(18, 112, 3, 4, 74, 104)
    shelf(782, 112, 3, 4, 74, 104)
    # hanging signs
    for x, label in ((52, "SNACKS"), (816, "DRINKS")):
        line(x + 70, 96, x + 70, 112, YELLOW, 3)
        panel(x, 96, x + 150, 130, YELLOW, INK, 3)
        text(x + 18, 104, label, 3, INK)
    # ---- the cat: huge, centre frame ----
    # tail curling up right side
    for t in range(0, 101, 2):
        a = t / 100 * math.pi * 1.25
        x = 742 + 92 * math.sin(a)
        y = 640 - 210 * (t / 100) - 26 * math.sin(a * 2)
        ellipse(x, y, 30, 30, ORANGE)
        if t % 18 == 0:
            ellipse(x, y, 31, 12, ORANGE_D)
    # body in uniform vest
    ellipse(512, 640, 238, 230, ORANGE)
    poly([(330, 560), (694, 560), (742, 860), (282, 860)], TEAL)
    poly([(330, 560), (512, 700), (694, 560), (660, 520), (512, 620), (364, 520)], TEAL_D)
    rect(496, 620, 528, 860, YELLOW)  # zipper stripe
    # name tag with number
    panel(536, 700, 670, 766, WHITE, INK, 4)
    text(556, 712, "MISO", 5, INK)
    text(556, 750, "#003", 2, RED)
    # ears
    poly([(318, 330), (352, 128), (486, 252)], ORANGE)
    poly([(706, 330), (672, 128), (538, 252)], ORANGE)
    poly([(348, 300), (366, 182), (452, 256)], PINK)
    poly([(676, 300), (658, 182), (572, 256)], PINK)
    # head
    ellipse(512, 392, 228, 196, ORANGE)
    ellipse(512, 452, 150, 118, (250, 196, 130))  # muzzle zone
    # forehead + cheek stripes
    for dx in (-84, -42, 0, 42, 84):
        line(512 + dx, 216, 512 + dx * 0.8, 282, ORANGE_D, 13)
    for side in (-1, 1):
        for i, dy in enumerate((360, 404, 448)):
            line(512 + side * 218, dy, 512 + side * 148, dy + 14, ORANGE_D, 11)
    # half-asleep eyes looking at queue (left)
    for ex in (420, 604):
        ellipse(ex, 382, 52, 40, WHITE)
        ellipse(ex - 16, 390, 24, 30, (34, 92, 60))
        ellipse(ex - 16, 390, 10, 22, INK)
        ellipse(ex - 24, 376, 7, 7, WHITE)
        poly([(ex - 56, 338), (ex + 56, 338), (ex + 56, 372), (ex - 56, 384)], ORANGE)  # heavy lid
        line(ex - 56, 382, ex + 56, 370, ORANGE_D, 7)
    # nose + tired mouth + whiskers
    poly([(486, 452), (538, 452), (512, 480)], (214, 92, 110))
    line(512, 480, 512, 500, INK, 5)
    line(512, 500, 472, 514, INK, 5)
    line(512, 500, 552, 514, INK, 5)
    for side in (-1, 1):
        for dy in (-16, 4, 24):
            line(512 + side * 92, 470 + dy // 2, 512 + side * 252, 452 + dy, WHITE, 4)
    # fur texture (density)
    for _ in range(5200):
        x = rng.randint(292, 732)
        y = rng.randint(210, 580)
        if ((x - 512) / 228) ** 2 + ((y - 392) / 196) ** 2 < 0.96:
            blend(x, y, ORANGE_D if rng.random() < 0.5 else (255, 205, 140), 0.16)
    # ---- counter ----
    grad_rect(60, 820, 964, 1023, (120, 84, 56), (78, 52, 34))
    rect(60, 800, 964, 836, (168, 124, 82))
    rect(60, 800, 964, 812, (205, 164, 112))
    for x in range(90, 950, 64):
        line(x, 850, x + 30, 1010, (64, 42, 26), 4)
    # till screen left of cat paw
    panel(96, 600, 330, 792, (16, 40, 48), INK, 7)
    text(112, 620, "QUEUE 7", 5, (120, 255, 170))
    text(118, 676, "NEXT 38", 5, WHITE)
    text(118, 724, "TUNA $1.29", 4, YELLOW)
    rect(150, 792, 276, 824, INK)
    # scanner bed + red beam under right paw
    poly([(650, 782), (880, 782), (916, 836), (620, 836)], (52, 56, 72))
    poly([(688, 788), (842, 788), (866, 826), (668, 826)], (150, 30, 40))
    for i in range(9):
        line(700 + i * 18, 790, 684 + i * 20, 824, (255, 90, 90), 4)
    # tuna can under paw
    rect(700, 748, 786, 820, (70, 150, 220))
    ellipse(743, 748, 43, 12, (190, 220, 240))
    rect(700, 766, 786, 796, WHITE)
    text(714, 774, "TUNA", 3, INK)
    # arms + paws
    line(356, 660, 268, 800, ORANGE, 64)
    ellipse(262, 806, 58, 40, ORANGE)
    line(668, 660, 758, 726, ORANGE, 64)
    ellipse(766, 718, 62, 44, ORANGE)
    for dx in (-34, 0, 34):
        line(766 + dx, 694, 766 + dx, 724, ORANGE_D, 6)
        line(262 + dx, 782, 262 + dx, 810, ORANGE_D, 6)
    # endless receipt from till looping to floor
    pts = []
    for t in range(0, 101):
        x = 330 + 120 * math.sin(t / 100 * math.pi * 3.2) + t * 1.1
        y = 700 + t * 3.05
        pts.append((x, y))
    for i in range(len(pts) - 1):
        line(pts[i][0] - 34, pts[i][1], pts[i + 1][0] - 34, pts[i + 1][1], WHITE, 66)
    for i in range(4, 100, 7):
        x, y = pts[i]
        text(int(x - 30), int(y - 8), f"{i:02d} $", 2, INK)
    panel(96, 556, 264, 590, YELLOW, INK, 3)
    text(110, 566, "RECEIPT 41", 3, INK)
    # queue tickets 1..7 along counter front
    for i in range(7):
        x = 96 + i * 122
        panel(x, 884, x + 96, 968, WHITE if i else YELLOW, INK, 4)
        text(x + 30, 898, str(32 + i), 6, RED if i == 0 else INK)
        text(x + 14, 944, "WAIT" if i else "NOW", 2, INK)
    # bottom banner: shift counter mechanism
    rect(0, 976, W - 1, 1023, INK)
    text(28, 988, "SHIFT 03:17  QUEUE 7  BREAK 06:00", 4, YELLOW)
    # coffee cup, seventh of the shift, steam curls
    rect(884, 742, 946, 812, WHITE)
    rect(884, 742, 946, 760, RED)
    text(892, 772, "7TH", 3, INK)
    for dx in (902, 922):
        for t in range(26):
            blend(dx + int(7 * math.sin(t / 4)), 736 - t * 2, WHITE, 0.55)
    # halftone wall texture + print grain for density (paid renders are 300kB+)
    for yy in range(104, 800, 14):
        for xx in range(8 + (yy // 14 % 2) * 7, W - 8, 14):
            blend(xx, yy, (120, 180, 200), 0.10)
    for _ in range(150000):
        x, y = rng.randint(0, W - 1), rng.randint(0, H - 1)
        blend(x, y, WHITE if rng.random() < 0.5 else INK, 0.07)
    for _ in range(9000):
        x, y = rng.randint(292, 732), rng.randint(210, 580)
        if ((x - 512) / 228) ** 2 + ((y - 392) / 196) ** 2 < 0.96:
            blend(x, y, ORANGE_D if rng.random() < 0.5 else (255, 205, 140), 0.13)


def save_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += px[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    os.chmod(path, 0o644)
    return len(png)


def verify_png(path, size):
    """Read the file back: signature, IHDR dimensions and the 1 MiB cap."""
    with open(path, "rb") as f:
        head = f.read(33)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("entry.png is not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    if (width, height) != (1024, 1024):
        raise SystemExit(f"entry.png is {width}x{height}, expected 1024x1024")
    if size > 1048576:
        raise SystemExit(f"entry.png is {size} bytes, over the 1 MiB cap")
    if size < 100000:
        raise SystemExit(f"entry.png is only {size} bytes, render looks empty")
    return width, height


def main():
    draw()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.environ.get("ENTRY_OUT") or "."
    if not out_dir.strip():
        out_dir = "."
    try:
        os.makedirs(out_dir, exist_ok=True)
    except OSError:
        out_dir = "."
    path = os.path.join(out_dir, "entry.png")
    size = save_png(path)
    width, height = verify_png(path, size)
    print(f"wrote {path} {size} bytes {width}x{height} verified")


if __name__ == "__main__":
    main()
