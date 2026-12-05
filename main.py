#!/usr/bin/env python3
"""news-image-20261205 varian2: one newspaper front page summing up the world
news of Saturday 5 December 2026, the full day. Pure stdlib: the program draws
the whole page in code and writes /output/entry.png (or $MAKEFUN_OUTPUT_DIR).
Deterministic, no network, no fonts on disk: text comes from the 5x7 bitmap
font below, pictures from shapes drawn by hand.

Front page plan (1024 x 1024, 24 stories, 8 regions):
  masthead  : THE WORLD IN ONE PICTURE / SATURDAY 5 DECEMBER 2026
  hero      : BITCOIN CRASHES TO $42,000 (chart) + F-16 DOWN OFF HORMUZ
  six tiles : Kyiv mall strike, Fujian tunnel fire, Reko Diq hostages,
              Sarov blast, Hasan execution, Bolton sentence
  world band: 16 one-line stories from every region
"""
import os
import struct
import zlib

W, H = 1024, 1024

PAPER = (246, 241, 229)
PAPER_D = (238, 231, 214)
INK = (22, 22, 22)
RED = (178, 28, 28)
RED_D = (140, 18, 18)
NAVY = (26, 48, 86)
NAVY_D = (16, 32, 60)
GOLD = (198, 158, 40)
TEAL = (14, 102, 92)
WHITE = (255, 255, 255)
GREY = (104, 100, 90)
SKY = (158, 196, 224)
SEA = (38, 92, 128)
ORANGE = (214, 104, 20)
GREEN = (36, 110, 60)

# ------------------------------------------------------------- bitmap font
# Each glyph is 7 rows of 5 bits, written as strings, top row first.
# Only capitals, digits and the punctuation the page needs.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11111", "00010", "00100", "00010", "00001", "10001", "01110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    ",": ("00000", "00000", "00000", "00000", "01100", "00100", "01000"),
    ":": ("00000", "01100", "01100", "00000", "01100", "01100", "00000"),
    ";": ("00000", "01100", "01100", "00000", "01100", "00100", "01000"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    "?": ("01110", "10001", "00001", "00110", "00100", "00000", "00100"),
    "-": ("00000", "00000", "00000", "01110", "00000", "00000", "00000"),
    "'": ("00100", "00100", "01000", "00000", "00000", "00000", "00000"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "$": ("00100", "01111", "10100", "01110", "00101", "11110", "00100"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "*": ("00000", "00100", "10101", "01110", "10101", "00100", "00000"),
    "&": ("01100", "10010", "10100", "01000", "10101", "10010", "01101"),
    "#": ("01010", "01010", "11111", "01010", "11111", "01010", "01010"),
    "@": ("01110", "10001", "10111", "10101", "10110", "10000", "01110"),
    "_": ("00000", "00000", "00000", "00000", "00000", "00000", "11111"),
    '"': ("01010", "01010", "00000", "00000", "00000", "00000", "00000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}
CHAR_W = 6  # 5 pixels of glyph + 1 of space


def text_width(s, scale):
    return len(s) * CHAR_W * scale - scale


# ------------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, c):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i], self.px[i + 1], self.px[i + 2] = c

    def get(self, x, y):
        i = (y * self.w + x) * 3
        return self.px[i], self.px[i + 1], self.px[i + 2]

    def rect(self, x, y, w, h, c):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            for xx in range(x0, x1):
                self.px[i], self.px[i + 1], self.px[i + 2] = c
                i += 3

    def hline(self, x, y, w, c, t=1):
        for dy in range(t):
            for xx in range(x, x + w):
                self.set(xx, y + dy, c)

    def vline(self, x, y, h, c, t=1):
        for dx in range(t):
            for yy in range(y, y + h):
                self.set(x + dx, yy, c)

    def line(self, x0, y0, x1, y1, c, t=1):
        dx, dy = abs(x1 - x0), -abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx + dy
        while True:
            for a in range(t):
                for b in range(t):
                    self.set(x0 + a, y0 + b, c)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 >= dy:
                err += dy
                x0 += sx
            if e2 <= dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, c, fill=False):
        x, y, d = 0, r, 3 - 2 * r
        while x <= y:
            if fill:
                for xx in range(cx - x, cx + x + 1):
                    self.set(xx, cy + y, c)
                    self.set(xx, cy - y, c)
                for xx in range(cx - y, cx + y + 1):
                    self.set(xx, cy + x, c)
                    self.set(xx, cy - x, c)
            else:
                for px, py in ((cx + x, cy + y), (cx - x, cy + y),
                               (cx + x, cy - y), (cx - x, cy - y),
                               (cx + y, cy + x), (cx - y, cy + x),
                               (cx + y, cy - x), (cx - y, cy - x)):
                    self.set(px, py, c)
            if d < 0:
                d += 4 * x + 6
            else:
                d += 4 * (x - y) + 10
                y -= 1
            x += 1

    def poly(self, pts, c):
        # filled polygon by scanline fill
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                for x in range(int(xs[i]), int(xs[i + 1]) + 1):
                    self.set(x, y, c)

    def frame(self, x, y, w, h, c, t=1):
        self.hline(x, y, w, c, t)
        self.hline(x, y + h - t, w, c, t)
        self.vline(x, y, h, c, t)
        self.vline(x + w - t, y, h, c, t)

    def text(self, x, y, s, scale, c):
        s = s.upper()
        cx = x
        for ch in s:
            g = FONT.get(ch, FONT[" "])
            for row in range(7):
                bits = g[row]
                for col in range(5):
                    if bits[col] == "1":
                        self.rect(cx + col * scale, y + row * scale,
                                  scale, scale, c)
            cx += CHAR_W * scale
        return cx

    def text_center(self, x, y, w, s, scale, c):
        tw = text_width(s, scale)
        return self.text(x + max(0, (w - tw) // 2), y, s, scale, c)

    def grain(self, amount=4, step=1):
        # deterministic paper grain: cheap integer hash per pixel, fixed seed
        for y in range(0, self.h, step):
            for x in range(0, self.w, step):
                hsh = (x * 374761393 + y * 668265263) & 0xFFFFFFFF
                hsh ^= hsh >> 13
                d = ((hsh & 0xFF) % (2 * amount + 1)) - amount
                if d:
                    r, g, b = self.get(x, y)
                    self.set(x, y, (max(0, min(255, r + d)),
                                    max(0, min(255, g + d)),
                                    max(0, min(255, b + d))))


def wrap(s, scale, max_w):
    words = s.upper().split(" ")
    lines, cur = [], ""
    for wd in words:
        trial = (cur + " " + wd).strip()
        if text_width(trial, scale) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    if cur:
        lines.append(cur)
    return lines


def write_png(cv, path):
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.px[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 6)

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", ihdr)
    png += chunk(b"IDAT", comp)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------ drawn pictures
def burst(cv, cx, cy, r, c1, c2):
    # explosion starburst: alternating long and short spikes
    pts = []
    for i in range(24):
        ang = i * 3.14159265 / 12.0
        rr = r if i % 2 == 0 else r * 0.45
        import math
        pts.append((int(cx + rr * math.cos(ang)), int(cy + rr * math.sin(ang))))
    cv.poly(pts, c1)
    cv.circle(cx, cy, max(2, r // 3), c2, fill=True)


def flame(cv, x, y, w, h, c1, c2):
    # a flame: stacked triangles, bright core
    cv.poly([(x, y + h), (x + w // 2, y), (x + w, y + h)], c1)
    cv.poly([(x + w // 4, y + h), (x + w // 2, y + h // 3),
             (x + 3 * w // 4, y + h)], c2)


def draw_jet(cv, x, y, s, body, wing):
    # side view of a fighter jet diving down-right, s = length scale
    pts = [(x, y + 6 * s), (x + 26 * s, y + 4 * s), (x + 40 * s, y + 8 * s),
           (x + 30 * s, y + 12 * s), (x + 20 * s, y + 16 * s),
           (x + 8 * s, y + 14 * s)]
    cv.poly(pts, body)
    cv.poly([(x + 14 * s, y + 10 * s), (x + 20 * s, y + 2 * s),
             (x + 24 * s, y + 10 * s)], wing)          # tail fin
    cv.poly([(x + 12 * s, y + 12 * s), (x + 22 * s, y + 20 * s),
             (x + 26 * s, y + 14 * s)], wing)          # swept wing
    cv.circle(x + 33 * s, y + 8 * s, max(1, s), WHITE, fill=True)
    # smoke trail behind
    for i in range(6):
        cv.circle(x - i * 4 * s, y + 6 * s - i * s, max(1, 2 * s - i // 2),
                  (200, 200, 200), fill=True)


def draw_chart(cv, x, y, w, h):
    # Bitcoin intraday chart: falls from $48,100 to $42,000, then a bounce.
    # panel
    cv.rect(x, y, w, h, NAVY_D)
    cv.frame(x, y, w, h, GOLD, 2)
    # gridlines
    for gy in range(1, 4):
        yy = y + h * gy // 4
        for gx in range(x + 4, x + w - 4, 8):
            cv.set(gx, yy, (60, 80, 120))
    # price labels: high at top right, low at bottom left
    cv.text(x + w - 64, y + 8, "$48,100", 1, (150, 170, 200))
    cv.text(x + 8, y + h - 22, "$42,000", 2, RED)
    # candlesticks descending, then a small bounce
    closes = [48100, 47400, 46800, 45900, 44700, 44100, 42900, 42100,
              41666, 43800, 45200, 44300]
    lo, hi = 41000, 49000
    bw = (w - 40) // len(closes)
    for i, c in enumerate(closes):
        cx = x + 20 + i * bw
        top = y + 14 + (hi - (c + 900)) * (h - 40) // (hi - lo)
        bot = y + 14 + (hi - (c - 900)) * (h - 40) // (hi - lo)
        col = RED if i < 8 else (GREEN if i >= 9 else (200, 120, 40))
        cv.rect(cx, top, max(3, bw - 6), max(4, bot - top), col)
        cv.vline(cx + max(1, (bw - 6) // 2), top - 6, bot - top + 12, col, 1)
    # the plunge line across the candles
    pts = []
    for i, c in enumerate(closes):
        px = x + 20 + i * bw + max(1, (bw - 6) // 2)
        py = y + 14 + (hi - c) * (h - 40) // (hi - lo)
        pts.append((px, py))
    for i in range(len(pts) - 1):
        cv.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1], WHITE, 2)
    # big low marker
    lx, ly = pts[8]
    cv.circle(lx, ly, 7, RED, fill=True)
    cv.circle(lx, ly, 7, WHITE)
    cv.text(lx - 52, ly + 12, "LOW $41,666", 1, WHITE)


def pictogram(cv, kind, x, y, s, c):
    # small square pictogram, s = box size, drawn at (x, y)
    if kind == "mall":
        cv.rect(x + s // 8, y + s // 3, s * 3 // 4, s * 2 // 3, NAVY)
        cv.rect(x + s // 8, y + s // 6, s * 3 // 4, s // 6, RED)
        for i in range(3):
            cv.rect(x + s // 4 + i * s // 4, y + s // 2, s // 8, s // 4, WHITE)
        burst(cv, x + s // 2, y + s // 4, s // 4, ORANGE, GOLD)
    elif kind == "tunnel":
        cv.rect(x, y + s // 4, s, s * 3 // 4, INK)
        cv.poly([(x + s // 6, y + s), (x + s // 2, y + s // 4),
                 (x + 5 * s // 6, y + s)], (60, 60, 60))
        flame(cv, x + s // 3, y + s // 2, s // 3, s // 2, ORANGE, GOLD)
        cv.rect(x + s // 6, y + 3 * s // 4, s // 3, s // 6, RED)
    elif kind == "mine":
        cv.poly([(x, y + s), (x + s // 2, y), (x + s, y + s)], (120, 100, 70))
        cv.poly([(x + s // 3, y + s), (x + s // 2, y + s // 2),
                 (x + 2 * s // 3, y + s)], INK)
        for i in range(3):
            fx = x + s // 5 + i * s // 4
            cv.circle(fx, y + s // 4, s // 12, WHITE, fill=True)
            cv.rect(fx - s // 20, y + s // 4, s // 10, s // 3, WHITE)
    elif kind == "atom":
        cv.circle(x + s // 2, y + s // 2, s // 8, RED, fill=True)
        for k in range(3):
            for a in range(0, 360, 6):
                import math
                t = a * 3.14159265 / 180.0
                ex = int(s // 2 * 0.95 * math.cos(t))
                ey = int(s // 2 * 0.45 * math.sin(t))
                if k == 1:
                    ex, ey = ey, ex
                elif k == 2:
                    ex, ey = int(ex * 0.7 - ey * 0.7), int(ex * 0.7 + ey * 0.7)
                cv.set(x + s // 2 + ex, y + s // 2 + ey, NAVY)
        burst(cv, x + 3 * s // 4, y + s // 4, s // 6, ORANGE, GOLD)
    elif kind == "gavel":
        cv.line(x + s // 6, y + s // 2, x + 5 * s // 6, y + s // 6, (120, 80, 30), 3)
        cv.rect(x + s // 2, y + s // 8, s // 3, s // 5, (120, 80, 30))
        cv.rect(x + s // 6, y + 3 * s // 4, s * 2 // 3, s // 8, (120, 80, 30))
    elif kind == "bars":
        for i in range(4):
            cv.vline(x + i * s // 3, y, s, INK, max(2, s // 12))
        cv.hline(x, y, s, INK, max(2, s // 12))
        cv.hline(x, y + s - max(2, s // 12), s, INK, max(2, s // 12))


# ------------------------------------------------------------- the front page
TILES = [
    ("mall", "KYIV MALL HIT BY MISSILE",
     "4 KILLED, 12 WOUNDED IN RUSSIAN STRIKE ON SHOPPING CENTRE"),
    ("tunnel", "FUJIAN TUNNEL FIRE",
     "TRUCK FIRE KILLS 26 IN HIGHWAY TUNNEL IN CHINA"),
    ("mine", "HOSTAGES AT REKO DIQ",
     "30 SEIZED AT PAKISTAN MINE, INCLUDING 2 AUSTRALIANS"),
    ("atom", "BLAST AT SAROV",
     "5 KILLED AT RUSSIAN NUCLEAR RESEARCH CENTRE"),
    ("gavel", "HASAN TO FACE FIRING SQUAD",
     "SUPREME COURT CLEARS SATURDAY EXECUTION AT FORT HOOD"),
    ("bars", "BOLTON GETS 6 MONTHS",
     "$2.25M FINE FOR KEEPING CLASSIFIED FILES"),
]

WORLD = [
    ("CLIMATE", "NOVEMBER FIRST MONTH PAST 2C, 2.05C ABOVE PRE-INDUSTRIAL"),
    ("EUROPE", "DENMARK OKs MORE US BASE ACCESS IN GREENLAND"),
    ("UKRAINE", "ABU DHABI TALKS END WITH NO DEAL"),
    ("YEMEN", "HOUTHIS HIT SAUDI PIER AT FARASAN PORT"),
    ("TRADE", "INDIA-US TALKS RESTART AFTER STALL"),
    ("MINERALS", "WORLD BANK $5BN COMPACT WITH INDIA, 8 NATIONS"),
    ("VISAS", "US LAUNCHES NATIONWIDE H-1B AUDIT"),
    ("GAZA", "HOSPITALS WARN FUEL NEARLY GONE"),
    ("CHIPS", "NVIDIA CEO REVERSES ON CHINA SMUGGLING"),
    ("CONGRESS", "DEMOCRATS LOCK IN 260 HOUSE SEATS"),
    ("MIGRANTS", "23 DEAD OFF TUNISIA, INCLUDING 4 CHILDREN"),
    ("WHITE HOUSE", "MIKE WALTZ NAMED SPOKESMAN"),
    ("CUBA", "PLANE DROPS LEAFLETS OVER HAVANA"),
    ("ARGENTINA", "OECD CUTS 2026 GROWTH FORECAST TO 0.8%"),
    ("INDONESIA", "MALANG BULLYING DEATH SPARKS OUTCRY"),
    ("MARKETS", "STOCKS SELL OFF AS GOLD HOLDS $3,783"),
]


def draw_page():
    cv = Canvas(W, H, PAPER)
    # ---- masthead
    cv.rect(0, 0, W, 112, NAVY)
    cv.text_center(0, 14, W, "THE WORLD IN ONE PICTURE", 4, WHITE)
    cv.hline(212, 54, 600, GOLD, 3)
    cv.text_center(0, 64, W, "SATURDAY 5 DECEMBER 2026", 2, WHITE)
    cv.text_center(0, 92, W, "24 STORIES - 8 REGIONS - THE FULL DAY",
                   1, GOLD)
    # ---- hero: bitcoin lead (left) + F-16 (right)
    cv.text(16, 128, "BITCOIN CRASHES", 4, RED)
    cv.text(16, 162, "TO $42,000", 4, RED)
    cv.text(16, 200, "13% IN 35 MINUTES - $3.6BN LIQUIDATED - FEAR 4/100",
            1, INK)
    draw_chart(cv, 16, 222, 620, 218)
    # F-16 panel
    px, py, pw, ph = 652, 124, 356, 328
    cv.rect(px, py, pw, ph, SKY)
    cv.rect(px, py + 250, pw, ph - 250, SEA)
    for wx in range(px + 10, px + pw - 10, 26):
        cv.hline(wx, py + 268, 14, (120, 170, 200), 2)
        cv.hline(wx + 8, py + 300, 14, (120, 170, 200), 2)
    cv.text(px + 16, py + 14, "F-16 DOWN", 3, NAVY_D)
    cv.text(px + 16, py + 44, "OFF HORMUZ", 3, NAVY_D)
    cv.text(px + 16, py + 78,
            "PILOT RESCUED OFF OMAN, CAUSE UNKNOWN", 1, NAVY_D)
    draw_jet(cv, px + 70, py + 140, 3, (60, 60, 60), (130, 130, 130))
    cv.text(px + 16, py + 316, "US JET CRASHES NEAR STRAIT OF HORMUZ",
            1, WHITE)
    cv.frame(px, py, pw, ph, NAVY, 2)
    # ---- six story tiles
    cv.text(16, 462, "SIX MORE STORIES THAT SHAPED THE DAY", 2, NAVY)
    cv.hline(16, 486, 992, GOLD, 2)
    tw, th, gap = 320, 124, 16
    for i, (kind, head, fact) in enumerate(TILES):
        tx = 16 + (i % 3) * (tw + gap)
        ty = 496 + (i // 3) * (th + gap)
        cv.rect(tx, ty, tw, th, PAPER_D)
        cv.frame(tx, ty, tw, th, GREY, 1)
        pictogram(cv, kind, tx + 12, ty + 14, 56, NAVY)
        lines = wrap(head, 2, tw - 96)
        yy = ty + 12
        for ln in lines[:2]:
            cv.text(tx + 84, yy, ln, 2, INK)
            yy += 30
        fl = wrap(fact, 1, tw - 24)
        for ln in fl[:2]:
            cv.text(tx + 12, ty + th - 40 + (fl.index(ln)) * 12, ln, 1, GREY)
    # ---- world band: 16 one-line stories
    cv.text(16, 772, "AROUND THE WORLD - 16 MORE STORIES", 2, NAVY)
    cv.hline(16, 796, 992, GOLD, 2)
    cw, ch = 242, 44
    for i, (tag, head) in enumerate(WORLD):
        cx = 16 + (i % 4) * (cw + 8)
        cy = 806 + (i // 4) * (ch + 4)
        cv.text(cx, cy, tag, 1, RED)
        lines = wrap(head, 1, cw - 4)
        cv.text(cx, cy + 12, lines[0], 1, INK)
        if len(lines) > 1:
            cv.text(cx, cy + 24, lines[1], 1, INK)
    # ---- footer
    cv.hline(16, 992, 992, INK, 1)
    cv.text_center(0, 1002, W,
                   "SOURCES: REUTERS, AP, TASS, CNN, FRANCE 24 - 5 DECEMBER 2026",
                   1, GREY)
    cv.grain(amount=3)
    return cv


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    cv = draw_page()
    path = os.path.join(out_dir, "entry.png")
    size = write_png(cv, path)
    print(f"wrote {path}: {cv.w}x{cv.h} {size} bytes")


if __name__ == "__main__":
    main()
