"""Night Shift Operator: Retro-Futuristic Mission Patch — make.fun entry.

Pure-stdlib supersampled rasteriser (no Pillow dependency in the grading
sandbox) drawing one original high-contrast mission patch: a cream robot
operator with an orange headset under a crescent moon, inside a stitched
circular patch with a bold ribbon. Writes a 1024x1024 PNG (gate: whole
PNG/JPEG, <=1 MiB, 1024x1024) to $MAKEFUN_OUTPUT_DIR/entry.png
(default /output/entry.png), mode 0644. Deterministic, no network.
"""
import math
import os
import struct
import zlib

SS = 2
W = H = 1024
NAVY = (13, 27, 62)
DEEP = (8, 16, 40)
CREAM = (250, 238, 205)
ORANGE = (244, 110, 44)
RED = (208, 48, 49)
TEAL = (24, 166, 166)
CYAN = (120, 235, 255)
GOLD = (255, 190, 64)
INK = (16, 20, 38)

FONT = {
    "A": "01110/10001/10001/11111/10001/10001/10001",
    "B": "11110/10001/10001/11110/10001/10001/11110",
    "C": "01110/10001/10000/10000/10000/10001/01110",
    "D": "11100/10010/10001/10001/10001/10010/11100",
    "E": "11111/10000/10000/11110/10000/10000/11111",
    "F": "11111/10000/10000/11110/10000/10000/10000",
    "G": "01110/10001/10000/10111/10001/10001/01111",
    "H": "10001/10001/10001/11111/10001/10001/10001",
    "I": "01110/00100/00100/00100/00100/00100/01110",
    "L": "10000/10000/10000/10000/10000/10000/11111",
    "M": "10001/11011/10101/10101/10001/10001/10001",
    "N": "10001/11001/10101/10011/10001/10001/10001",
    "O": "01110/10001/10001/10001/10001/10001/01110",
    "P": "11110/10001/10001/11110/10000/10000/10000",
    "R": "11110/10001/10001/11110/10100/10010/10001",
    "S": "01111/10000/10000/01110/00001/00001/11110",
    "T": "11111/00100/00100/00100/00100/00100/00100",
    "V": "10001/10001/10001/10001/10001/01010/00100",
    "Y": "10001/10001/01010/00100/00100/00100/00100",
    "0": "01110/10001/10011/10101/11001/10001/01110",
    "2": "01110/10001/00001/00110/01000/10000/11111",
    "3": "11110/00001/00001/01110/00001/00001/11110",
    "7": "11111/00001/00010/00100/01000/01000/01000",
    "8": "01110/10001/10001/01110/10001/10001/01110",
    ":": "00000/00100/00100/00000/00100/00100/00000",
    ".": "00000/00000/00000/00000/00000/00110/00110",
    "-": "00000/00000/00000/11111/00000/00000/00000",
    " ": "00000/00000/00000/00000/00000/00000/00000",
}


class Canvas:
    def __init__(self, bg):
        self.w, self.h = W * SS, H * SS
        self.px = bytearray(bg * (self.w * self.h))

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= self.h:
            return
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        if x1 < x0:
            return
        i = (y * self.w + x0) * 3
        self.px[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

    def poly(self, pts, col):
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        for y in range(max(0, int(min(ys))), min(self.h, int(max(ys)) + 1)):
            xs = []
            for (x1, y1), (x2, y2) in zip(p, p[1:] + p[:1]):
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for a, b in zip(xs[::2], xs[1::2]):
                self._span(y, int(a), int(b), col)

    def ellipse(self, cx, cy, rx, ry, col, rot=0.0):
        pts = []
        for i in range(72):
            a = 2 * math.pi * i / 72
            x, y = rx * math.cos(a), ry * math.sin(a)
            pts.append((cx + x * math.cos(rot) - y * math.sin(rot),
                        cy + x * math.sin(rot) + y * math.cos(rot)))
        self.poly(pts, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def ring(self, cx, cy, r, width, col, a0=0.0, a1=2 * math.pi):
        steps = max(24, int(abs(a1 - a0) * 60))
        outer = [(cx + (r + width / 2) * math.cos(a0 + (a1 - a0) * i / steps),
                  cy + (r + width / 2) * math.sin(a0 + (a1 - a0) * i / steps))
                 for i in range(steps + 1)]
        inner = [(cx + (r - width / 2) * math.cos(a0 + (a1 - a0) * i / steps),
                  cy + (r - width / 2) * math.sin(a0 + (a1 - a0) * i / steps))
                 for i in range(steps, -1, -1)]
        self.poly(outer + inner, col)

    def rrect(self, x0, y0, x1, y1, r, col):
        pts = []
        for cx, cy, a0 in ((x1 - r, y0 + r, -math.pi / 2), (x1 - r, y1 - r, 0),
                           (x0 + r, y1 - r, math.pi / 2), (x0 + r, y0 + r, math.pi)):
            for i in range(13):
                a = a0 + math.pi / 2 * i / 12
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.poly(pts, col)

    def line(self, x1, y1, x2, y2, width, col):
        dx, dy = x2 - x1, y2 - y1
        n = math.hypot(dx, dy) or 1
        px, py = -dy / n * width / 2, dx / n * width / 2
        self.poly([(x1 + px, y1 + py), (x2 + px, y2 + py),
                   (x2 - px, y2 - py), (x1 - px, y1 - py)], col)
        self.circle(x1, y1, width / 2, col)
        self.circle(x2, y2, width / 2, col)

    def star(self, cx, cy, r, col, rot=-math.pi / 2):
        pts = []
        for i in range(10):
            a = rot + i * math.pi / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, col)

    def text(self, s, cx, cy, scale, col, tracking=2):
        width = len(s) * (5 + tracking) * scale - tracking * scale
        x = cx - width / 2
        for ch in s:
            rows = FONT[ch].split("/")
            for ry, row in enumerate(rows):
                for rx, bit in enumerate(row):
                    if bit == "1":
                        self.poly([(x + rx * scale, cy + ry * scale),
                                   (x + (rx + 1) * scale, cy + ry * scale),
                                   (x + (rx + 1) * scale, cy + (ry + 1) * scale),
                                   (x + rx * scale, cy + (ry + 1) * scale)], col)
            x += (5 + tracking) * scale

    def save(self, path):
        raw = bytearray()
        for y in range(H):
            raw.append(0)
            for x in range(W):
                r = g = b = 0
                for dy in range(SS):
                    base = ((y * SS + dy) * self.w + x * SS) * 3
                    for dx in range(SS):
                        i = base + dx * 3
                        r += self.px[i]; g += self.px[i + 1]; b += self.px[i + 2]
                n = SS * SS
                raw += bytes((r // n, g // n, b // n))

        def chunk(kind, data):
            c = struct.pack(">I", len(data)) + kind + data
            return c + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

        png = (b"\x89PNG\r\n\x1a\n"
               + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
               + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
               + chunk(b"IEND", b""))
        assert len(png) <= 1048576, len(png)
        with open(path, "wb") as fh:
            fh.write(png)
        os.chmod(path, 0o644)
        return len(png)


def draw():
    c = Canvas(DEEP)
    # subtle screen-print rays behind the patch
    for i in range(24):
        a = i * math.pi / 12
        c.line(512, 512, 512 + 760 * math.cos(a), 512 + 760 * math.sin(a),
               26, (11, 22, 52) if i % 2 else DEEP)
    # patch body + stitched border
    c.circle(512, 512, 478, ORANGE)
    c.circle(512, 512, 452, CREAM)
    c.circle(512, 512, 430, NAVY)
    for i in range(64):  # cream stitch dashes on the orange rim
        a = i * 2 * math.pi / 64
        c.line(512 + 458 * math.cos(a), 512 + 458 * math.sin(a),
               512 + 472 * math.cos(a + 0.035), 512 + 472 * math.sin(a + 0.035),
               7, CREAM)
    c.ring(512, 512, 414, 5, TEAL)
    # stars (fixed positions, deterministic)
    for x, y, r in [(190, 300, 13), (250, 190, 9), (800, 250, 12), (845, 390, 8),
                    (165, 470, 8), (735, 160, 8), (300, 770, 9), (770, 720, 10),
                    (205, 650, 7), (860, 560, 7)]:
        c.star(x, y, r, GOLD)
    for x, y in [(350, 150), (660, 130), (880, 470), (140, 380), (690, 800),
                 (330, 830), (590, 175), (240, 560)]:
        c.circle(x, y, 5, CREAM)
    # crescent moon, top left, with a small planet top right
    c.circle(268, 268, 92, GOLD)
    c.circle(312, 238, 82, NAVY)
    c.circle(790, 300, 44, TEAL)
    c.ellipse(790, 300, 78, 20, ORANGE, rot=-0.35)
    c.circle(790, 300, 44, TEAL)
    c.circle(774, 284, 11, (90, 205, 205))
    # orbit swoosh behind the operator
    pts = []
    for i in range(81):
        a = math.pi * (0.08 + 0.84 * i / 80)
        pts.append((512 + 345 * math.cos(a), 565 + 150 * math.sin(a)))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        c.line(x1, y1, x2, y2, 13, RED)
    # operator torso / flight suit
    c.poly([(372, 800), (412, 640), (612, 640), (652, 800)], TEAL)
    c.poly([(462, 640), (562, 640), (512, 725)], CREAM)
    c.rrect(452, 725, 572, 792, 16, INK)
    c.circle(482, 758, 13, RED)
    c.circle(522, 758, 13, GOLD)
    c.circle(558, 758, 13, CYAN)
    c.star(512, 688, 20, ORANGE)
    # arms raised to the headset (night-shift "on comms" pose)
    c.line(420, 680, 330, 560, 52, TEAL)
    c.line(604, 680, 694, 560, 52, TEAL)
    c.circle(330, 552, 34, CREAM)
    c.circle(694, 552, 34, CREAM)
    # head
    c.rrect(352, 292, 672, 648, 92, CREAM)
    c.rrect(352, 292, 672, 360, 60, ORANGE)          # helmet cap stripe
    c.rrect(392, 386, 632, 566, 70, INK)             # visor
    c.ellipse(462, 468, 34, 46, CYAN)                # eyes: wide awake
    c.ellipse(562, 468, 34, 46, CYAN)
    c.circle(474, 448, 11, CREAM)
    c.circle(574, 448, 11, CREAM)
    c.ring(512, 512, 44, 11, GOLD, math.pi * 0.15, math.pi * 0.85)  # grin
    c.circle(414, 540, 17, ORANGE)                   # cheeks
    c.circle(610, 540, 17, ORANGE)
    # headset + mic boom
    c.ring(512, 470, 196, 30, ORANGE, math.pi * 1.02, math.pi * 1.98)
    c.rrect(300, 452, 372, 596, 34, RED)
    c.rrect(652, 452, 724, 596, 34, RED)
    c.circle(336, 524, 22, CREAM)
    c.circle(688, 524, 22, CREAM)
    c.line(688, 590, 612, 636, 15, RED)
    c.circle(604, 640, 20, INK)
    c.circle(604, 640, 9, CYAN)
    # antenna with star beacon
    c.line(512, 292, 512, 244, 16, CREAM)
    c.star(512, 218, 34, GOLD)
    c.star(512, 218, 16, ORANGE)
    # lettering: title above, ribbon below
    c.rrect(246, 106, 778, 176, 30, ORANGE)
    c.rrect(258, 116, 766, 166, 24, NAVY)
    c.text("NIGHT SHIFT", 512, 121, 6, CREAM)
    c.poly([(212, 772), (812, 772), (852, 828), (812, 884), (212, 884),
            (172, 828)], ORANGE)
    c.poly([(212, 772), (172, 828), (212, 884), (252, 828)], RED)
    c.poly([(812, 772), (852, 828), (812, 884), (772, 828)], RED)
    c.text("OPERATOR", 512, 794, 10, INK)
    c.text("03:00", 512, 888, 4, GOLD)
    # small sparkle accents flanking the timestamp for balance
    c.star(404, 902, 11, CREAM)
    c.star(620, 902, 11, CREAM)
    return c


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    size = draw().save(path)
    print(f"wrote {path} (1024x1024, {size} bytes)")


if __name__ == "__main__":
    main()
