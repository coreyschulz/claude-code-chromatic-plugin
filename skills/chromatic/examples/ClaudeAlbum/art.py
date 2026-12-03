"""art.py - every picture in Claude Album, drawn in code.

    font_image()        a 5x7 variable-width font for the dialogue box
    frame_image() ...   the dialogue frame and cursor
    BACKGROUNDS         name -> function returning a 160x144 image
    noelle(), iris()    48x96 portrait sheets, one frame per expression

Background painters draw freely and finish with quantize(), which forces the
picture into what the Game Boy Color can show: four colours in any 8x8 tile
and seven four-colour palettes in all.
"""
from __future__ import annotations

import math
import random
from collections import Counter

from PIL import Image, ImageDraw


def C(color: str) -> tuple[int, int, int]:
    color = color.lstrip("#")
    return tuple(int(color[i:i + 2], 16) for i in (0, 2, 4))


# ------------------------------------------------------------------ font --
# Classic 5x7 dot-matrix glyphs, one byte per column, bit 0 at the top.
GLYPHS = {
    " ": [0, 0], "!": [0x5F], '"': [0x03, 0x00, 0x03], "#": [0x14, 0x7F, 0x14, 0x7F, 0x14],
    "$": [0x24, 0x2A, 0x7F, 0x2A, 0x12], "%": [0x23, 0x13, 0x08, 0x64, 0x62],
    "&": [0x36, 0x49, 0x56, 0x20, 0x50], "'": [0x03], "(": [0x1C, 0x22, 0x41], ")": [0x41, 0x22, 0x1C],
    "*": [0x2A, 0x1C, 0x7F, 0x1C, 0x2A], "+": [0x08, 0x08, 0x3E, 0x08, 0x08], ",": [0x80, 0x60],
    "-": [0x08, 0x08, 0x08, 0x08], ".": [0x40], "/": [0x20, 0x10, 0x08, 0x04, 0x02],
    "0": [0x3E, 0x51, 0x49, 0x45, 0x3E], "1": [0x42, 0x7F, 0x40], "2": [0x72, 0x49, 0x49, 0x49, 0x46],
    "3": [0x21, 0x41, 0x49, 0x4D, 0x33], "4": [0x18, 0x14, 0x12, 0x7F, 0x10],
    "5": [0x27, 0x45, 0x45, 0x45, 0x39], "6": [0x3C, 0x4A, 0x49, 0x49, 0x31],
    "7": [0x41, 0x21, 0x11, 0x09, 0x07], "8": [0x36, 0x49, 0x49, 0x49, 0x36],
    "9": [0x46, 0x49, 0x49, 0x29, 0x1E], ":": [0x14], ";": [0x40, 0x34],
    "<": [0x08, 0x14, 0x22, 0x41], "=": [0x14, 0x14, 0x14, 0x14], ">": [0x41, 0x22, 0x14, 0x08],
    "?": [0x02, 0x01, 0x59, 0x09, 0x06], "@": [0x3E, 0x41, 0x5D, 0x59, 0x4E],
    "A": [0x7C, 0x12, 0x11, 0x12, 0x7C], "B": [0x7F, 0x49, 0x49, 0x49, 0x36],
    "C": [0x3E, 0x41, 0x41, 0x41, 0x22], "D": [0x7F, 0x41, 0x41, 0x41, 0x3E],
    "E": [0x7F, 0x49, 0x49, 0x49, 0x41], "F": [0x7F, 0x09, 0x09, 0x09, 0x01],
    "G": [0x3E, 0x41, 0x41, 0x51, 0x73], "H": [0x7F, 0x08, 0x08, 0x08, 0x7F], "I": [0x41, 0x7F, 0x41],
    "J": [0x20, 0x40, 0x41, 0x3F, 0x01], "K": [0x7F, 0x08, 0x14, 0x22, 0x41],
    "L": [0x7F, 0x40, 0x40, 0x40, 0x40], "M": [0x7F, 0x02, 0x1C, 0x02, 0x7F],
    "N": [0x7F, 0x04, 0x08, 0x10, 0x7F], "O": [0x3E, 0x41, 0x41, 0x41, 0x3E],
    "P": [0x7F, 0x09, 0x09, 0x09, 0x06], "Q": [0x3E, 0x41, 0x51, 0x21, 0x5E],
    "R": [0x7F, 0x09, 0x19, 0x29, 0x46], "S": [0x26, 0x49, 0x49, 0x49, 0x32],
    "T": [0x03, 0x01, 0x7F, 0x01, 0x03], "U": [0x3F, 0x40, 0x40, 0x40, 0x3F],
    "V": [0x1F, 0x20, 0x40, 0x20, 0x1F], "W": [0x3F, 0x40, 0x38, 0x40, 0x3F],
    "X": [0x63, 0x14, 0x08, 0x14, 0x63], "Y": [0x03, 0x04, 0x78, 0x04, 0x03],
    "Z": [0x61, 0x59, 0x49, 0x4D, 0x43], "[": [0x7F, 0x41, 0x41], "\\": [0x02, 0x04, 0x08, 0x10, 0x20],
    "]": [0x41, 0x41, 0x7F], "^": [0x04, 0x02, 0x01, 0x02, 0x04], "_": [0x40, 0x40, 0x40, 0x40, 0x40],
    "`": [0x01, 0x02], "a": [0x20, 0x54, 0x54, 0x78], "b": [0x7F, 0x44, 0x44, 0x38],
    "c": [0x38, 0x44, 0x44, 0x28], "d": [0x38, 0x44, 0x44, 0x7F], "e": [0x38, 0x54, 0x54, 0x18],
    "f": [0x08, 0x7E, 0x09, 0x02], "g": [0x18, 0xA4, 0xA4, 0x7C], "h": [0x7F, 0x04, 0x04, 0x78],
    "i": [0x7D], "j": [0x80, 0x80, 0x7D], "k": [0x7F, 0x10, 0x28, 0x44], "l": [0x7F],
    "m": [0x7C, 0x04, 0x78, 0x04, 0x78], "n": [0x7C, 0x04, 0x04, 0x78], "o": [0x38, 0x44, 0x44, 0x38],
    "p": [0xFC, 0x24, 0x24, 0x18], "q": [0x18, 0x24, 0x24, 0xFC], "r": [0x7C, 0x08, 0x04, 0x04],
    "s": [0x48, 0x54, 0x54, 0x24], "t": [0x04, 0x3F, 0x44, 0x20], "u": [0x3C, 0x40, 0x40, 0x7C],
    "v": [0x1C, 0x20, 0x40, 0x20, 0x1C], "w": [0x3C, 0x40, 0x30, 0x40, 0x3C],
    "x": [0x44, 0x28, 0x10, 0x28, 0x44], "y": [0x1C, 0xA0, 0xA0, 0x7C], "z": [0x64, 0x54, 0x4C],
    "{": [0x08, 0x36, 0x41], "|": [0x7F], "}": [0x41, 0x36, 0x08], "~": [0x02, 0x01, 0x02, 0x01],
}
SPACING = 1


def glyph_width(char: str) -> int:
    """Pixels the dialogue box advances for one character."""
    return len(GLYPHS.get(char, GLYPHS["?"])) + SPACING


def text_width(message: str) -> int:
    return sum(glyph_width(c) for c in message)


def font_image() -> Image.Image:
    """GB Studio font sheet: 16 glyph cells per row from ASCII 32. Magenta marks
    the part of a cell the glyph does not use, which is how GB Studio learns
    each glyph's width."""
    paper, ink, unused = (224, 248, 207), (7, 24, 33), (255, 0, 255)
    image = Image.new("RGB", (128, 112), unused)
    for code in range(32, 127):
        columns = GLYPHS[chr(code)]
        cx, cy = ((code - 32) % 16) * 8, ((code - 32) // 16) * 8
        for x in range(len(columns) + SPACING):
            for y in range(8):
                on = x < len(columns) and columns[x] >> y & 1
                image.putpixel((cx + x, cy + y), ink if on else paper)
    return image


def stamp_text(image, message, x, y, color, scale=1, shadow=None, gap=1):
    """Draw text with the 5x7 font straight onto a picture. Returns the width."""
    color = C(color) if isinstance(color, str) else color
    shadow = C(shadow) if isinstance(shadow, str) else shadow
    start = x
    for char in message:
        columns = GLYPHS.get(char, GLYPHS["?"])
        for pass_color, dx, dy in ((shadow, scale, scale), (color, 0, 0)):
            if pass_color is None:
                continue
            for cx, bits in enumerate(columns):
                for cy in range(8):
                    if bits >> cy & 1:
                        for sy in range(scale):
                            for sx in range(scale):
                                px, py = x + cx * scale + sx + dx, y + cy * scale + sy + dy
                                if 0 <= px < image.width and 0 <= py < image.height:
                                    image.putpixel((px, py), pass_color)
        x += (len(columns) + gap) * scale
    return x - start


def measure(message, scale=1, gap=1):
    return sum((len(GLYPHS.get(c, GLYPHS["?"])) + gap) * scale for c in message) - gap * scale


def centered(image, message, y, color, scale=1, shadow=None, gap=1):
    stamp_text(image, message, (image.width - measure(message, scale, gap)) // 2, y, color, scale, shadow, gap)


# The four greens GB Studio reads as UI colours 0-3.
UI0, UI1, UI2, UI3 = (224, 248, 207), (134, 192, 108), (48, 104, 80), (7, 24, 33)


def frame_image() -> Image.Image:
    """24x24 nine-slice dialogue frame: a thin double rule."""
    image = Image.new("RGB", (24, 24), UI0)
    d = ImageDraw.Draw(image)
    d.rectangle((1, 1, 22, 22), outline=UI2)
    d.rectangle((3, 3, 20, 20), outline=UI1)
    for x, y in ((1, 1), (22, 1), (1, 22), (22, 22)):
        image.putpixel((x, y), UI0)
    return image


def cursor_image() -> Image.Image:
    image = Image.new("RGB", (8, 8), UI0)
    for y, row in enumerate(["........", ".3......", ".33.....", ".333....", ".33.....", ".3......", "........", "........"]):
        for x, ch in enumerate(row):
            if ch == "3":
                image.putpixel((x, y), UI3)
    return image


# ------------------------------------------------------------ primitives --
BAYER = [[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]


def dith(x: int, y: int, f: float) -> bool:
    return (BAYER[y % 4][x % 4] + 0.5) / 16 < f


def vgrad(image, box, stops):
    """Vertical dithered gradient through the colour stops."""
    x0, y0, x1, y1 = box
    stops = [C(s) for s in stops]
    for y in range(y0, y1):
        t = (y - y0) / max(1, y1 - y0 - 1) * (len(stops) - 1)
        i = min(int(t), len(stops) - 2)
        f = t - i
        for x in range(x0, x1):
            image.putpixel((x, y), stops[i + 1] if dith(x, y, f) else stops[i])


def blend(image, box, color, f):
    x0, y0, x1, y1 = box
    color = C(color)
    for y in range(max(0, y0), min(image.height, y1)):
        for x in range(max(0, x0), min(image.width, x1)):
            if dith(x, y, f):
                image.putpixel((x, y), color)


def glow(image, cx, cy, radius, color, strength=1.0, only=None):
    """Dithered radial light. `only` restricts it to pixels of those colours."""
    color = C(color)
    only = {C(o) for o in only} if only else None
    for y in range(max(0, cy - radius), min(image.height, cy + radius + 1)):
        for x in range(max(0, cx - radius), min(image.width, cx + radius + 1)):
            d = math.hypot(x - cx, y - cy) / radius
            if d < 1 and dith(x, y, (1 - d) ** 1.5 * strength):
                if only is None or image.getpixel((x, y)) in only:
                    image.putpixel((x, y), color)


def cone(image, apex, base_y, half_width, color, strength=0.5, only=None):
    """Light falling from a lamp: a dithered triangle that fades downward."""
    ax, ay = apex
    color = C(color)
    only = {C(o) for o in only} if only else None
    for y in range(ay, min(image.height, base_y)):
        t = (y - ay) / (base_y - ay)
        w = 2 + half_width * t
        for x in range(int(ax - w), int(ax + w) + 1):
            if 0 <= x < image.width:
                edge = 1 - abs(x - ax) / (w + 0.01)
                if dith(x, y, strength * (1 - t * 0.6) * min(1, edge * 2)):
                    if only is None or image.getpixel((x, y)) in only:
                        image.putpixel((x, y), color)


def snow(image, seed, count, box, colors, big=0.15, only=None):
    rng = random.Random(seed)
    x0, y0, x1, y1 = box
    colors = [C(c) for c in colors]
    only = {C(o) for o in only} if only else None
    for _ in range(count):
        x, y = rng.randrange(x0, x1), rng.randrange(y0, y1)
        if only is not None and image.getpixel((x, y)) not in only:
            continue
        color = colors[0] if rng.random() < 0.6 else colors[-1]
        image.putpixel((x, y), color)
        if rng.random() < big and x + 1 < x1 and y + 1 < y1:
            image.putpixel((x + 1, y), color)
            image.putpixel((x, y + 1), color)
            image.putpixel((x + 1, y + 1), color)


def _dist(a, b):
    return (a[0] - b[0]) ** 2 * 2 + (a[1] - b[1]) ** 2 * 4 + (a[2] - b[2]) ** 2 * 3


def quantize(image: Image.Image, max_palettes: int = 7, palettes: list | None = None) -> Image.Image:
    """Force a picture into Game Boy Color limits (see module docstring).
    Pass `palettes` (lists of up to four colours) to choose them by hand for
    a crowded picture; otherwise they are worked out from the tiles."""
    given = [{tuple(v & 0xF8 for v in C(c)) for c in p} for p in palettes] if palettes else None
    image = image.convert("RGB")
    w, h = image.size
    px = image.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            px[x, y] = (r & 0xF8, g & 0xF8, b & 0xF8)
    tiles = {}
    for ty in range(h // 8):
        for tx in range(w // 8):
            counts = Counter(px[tx * 8 + i, ty * 8 + j] for j in range(8) for i in range(8))
            while len(counts) > 4:                      # fold the rarest colour into its neighbour
                rare = min(counts, key=counts.get)
                n = counts.pop(rare)
                near = min(counts, key=lambda c: _dist(c, rare))
                counts[near] += n
                for j in range(8):
                    for i in range(8):
                        if px[tx * 8 + i, ty * 8 + j] == rare:
                            px[tx * 8 + i, ty * 8 + j] = near
            tiles[tx, ty] = frozenset(counts)
    usage = Counter(tiles.values())
    palettes: list[set] = list(given or [])
    for colors in [] if given else sorted(usage, key=lambda s: (-len(s), -usage[s])):
        if any(colors <= p for p in palettes):
            continue
        fit = min((p for p in palettes if len(p | colors) <= 4), key=lambda p: len(p | colors), default=None)
        if fit is not None:
            fit |= colors
        elif len(palettes) < max_palettes:
            palettes.append(set(colors))
    tile_palette = {}
    image.info["snapped"] = sum(1 for colors in tiles.values() if not any(colors <= p for p in palettes))
    for (tx, ty), colors in tiles.items():
        home = next((k for k, p in enumerate(palettes) if colors <= p), None)
        if home is None:
            home = min(range(len(palettes)),
                       key=lambda k: sum(min(_dist(c, q) for q in palettes[k]) for c in colors))
            for j in range(8):
                for i in range(8):
                    c = px[tx * 8 + i, ty * 8 + j]
                    px[tx * 8 + i, ty * 8 + j] = min(palettes[home], key=lambda q: _dist(c, q))
        tile_palette[tx, ty] = home
    # Lightest colour first, the order the console's colour indices use.
    ordered = [sorted(p, key=lambda c: -(c[0] * 2 + c[1] * 4 + c[2])) for p in palettes]
    image.info["palettes"] = ordered
    image.info["tile_palette"] = [tile_palette[tx, ty] for ty in range(h // 8) for tx in range(w // 8)]
    return image


GREENS = [(224, 248, 207), (134, 192, 108), (48, 104, 80), (7, 24, 33)]


def indexed(image: Image.Image) -> Image.Image:
    """A quantized picture redrawn in the four greens GB Studio reads as colour
    indices 0-3; each tile's real colours come from its palette."""
    palettes, tile_palette = image.info["palettes"], image.info["tile_palette"]
    out = Image.new("RGB", image.size)
    w = image.width // 8
    for y in range(image.height):
        for x in range(image.width):
            palette = palettes[tile_palette[(y // 8) * w + x // 8]]
            out.putpixel((x, y), GREENS[palette.index(image.getpixel((x, y)))])
    return out


# ----------------------------------------------------------- backgrounds --
NIGHT0, NIGHT1, NIGHT2, NIGHT3 = "#080818", "#101838", "#182858", "#284078"
SNOW_W, SNOW_B = "#f0f8f8", "#90a8d8"
LAMP, LAMP_D = "#f8e8a0", "#d8a850"
INK = "#080810"


def bg_snow(seed=7, count=150) -> Image.Image:
    """Falling snow in the dark, behind narration."""
    image = Image.new("RGB", (160, 144))
    vgrad(image, (0, 0, 160, 144), [NIGHT0, NIGHT1, NIGHT1, NIGHT2])
    snow(image, seed, count, (0, 0, 160, 144), [SNOW_W, SNOW_B])
    return quantize(image)


def bg_title() -> Image.Image:
    image = Image.new("RGB", (160, 144))
    vgrad(image, (0, 0, 160, 120), [NIGHT0, NIGHT1, NIGHT2, NIGHT3])
    d = ImageDraw.Draw(image)
    # Street lamp and its light.
    cone(image, (40, 76), 122, 30, LAMP, 0.45)
    glow(image, 40, 75, 9, LAMP, 1.0)
    d.rectangle((39, 78, 40, 121), fill=C(INK))
    d.rectangle((36, 72, 43, 73), fill=C(INK))
    d.rectangle((38, 74, 41, 76), fill=C(LAMP))
    # Snowy ground.
    d.rectangle((0, 120, 159, 143), fill=C(SNOW_W))
    for x in range(160):
        rise = int(2 * math.sin(x / 13) + 1.5 * math.sin(x / 5 + 1))
        d.line((x, 119 - rise, x, 121), fill=C(SNOW_W))
    blend(image, (0, 128, 160, 144), SNOW_B, 0.35)
    blend(image, (0, 138, 160, 144), SNOW_B, 0.7)

    # Three figures: two together in the light, one apart at its edge.
    def figure(x, height, long_hair=False, skirt=False):
        top = 121 - height
        d.ellipse((x - 3, top, x + 3, top + 7), fill=C(INK))
        if long_hair:
            d.rectangle((x - 4, top + 3, x + 4, top + 13), fill=C(INK))
        body = [(x - 4, top + 8), (x + 4, top + 8), (x + 6, 113), (x - 6, 113)] if skirt else \
               [(x - 4, top + 8), (x + 4, top + 8), (x + 4, 113), (x - 4, 113)]
        d.polygon(body, fill=C(INK))
        d.rectangle((x - 3, 113, x - 1, 121), fill=C(INK))
        d.rectangle((x + 1, 113, x + 3, 121), fill=C(INK))
    figure(30, 30)
    figure(45, 26, skirt=True)
    figure(112, 27, long_hair=True, skirt=True)
    snow(image, 3, 120, (0, 0, 160, 118), [SNOW_W, SNOW_B], only=[NIGHT0, NIGHT1, NIGHT2, NIGHT3])
    centered(image, "CLAUDE", 12, SNOW_W, scale=3, shadow="#3858a8")
    centered(image, "ALBUM", 42, SNOW_W, scale=3, shadow="#3858a8")
    centered(image, "PRESS START", 132, "#182858")
    return quantize(image)


def bg_room() -> Image.Image:
    """The practice room on the night of the winter festival."""
    WALL, WALL_D, WOOD, WOOD_D, WOOD_L = "#c8a888", "#a88868", "#704830", "#402818", "#986840"
    image = Image.new("RGB", (160, 144), C(WALL))
    d = ImageDraw.Draw(image)
    blend(image, (0, 0, 160, 16), WALL_D, 0.5)
    # Wainscot and floor.
    d.rectangle((0, 72, 159, 103), fill=C(WOOD_L))
    d.rectangle((0, 72, 159, 73), fill=C(WOOD))
    for x in range(0, 160, 16):
        d.line((x + 7, 76, x + 7, 103), fill=C(WOOD))
    d.rectangle((0, 104, 159, 143), fill=C(WOOD))
    for y in range(111, 144, 8):
        d.line((0, y, 159, y), fill=C(WOOD_D))
    for i, x in enumerate(range(4, 160, 24)):
        d.line((x + (i % 2) * 8, 104, x + (i % 2) * 8, 143), fill=C(WOOD_D))
    # Window: dusk and snow.
    vgrad(image, (10, 10, 54, 58), ["#283868", "#405090", "#6878b0"])
    snow(image, 11, 36, (10, 10, 54, 58), [SNOW_W, "#c0d0f0"], big=0.3)
    d.rectangle((8, 8, 55, 59), outline=C(WOOD_D))
    d.rectangle((9, 9, 54, 58), outline=C(WOOD))
    d.rectangle((31, 10, 32, 58), fill=C(WOOD))
    d.rectangle((10, 33, 54, 34), fill=C(WOOD))
    d.rectangle((6, 60, 57, 62), fill=C(WOOD_D))
    d.rectangle((10, 55, 54, 58), fill=C(SNOW_W))          # snow on the sill
    # Amp under the window.
    d.rectangle((12, 76, 43, 103), fill=C("#282830"), outline=C(INK))
    for y in range(82, 100, 2):
        for x in range(16, 40, 2):
            if (x + y) % 4 == 0:
                image.putpixel((x, y), C("#585868"))
    d.rectangle((14, 78, 41, 80), fill=C("#585868"))
    image.putpixel((38, 79), C("#f85848"))
    # Upright piano on the right.
    d.rectangle((108, 44, 159, 103), fill=C(WOOD_D), outline=C(INK))
    d.rectangle((110, 46, 159, 48), fill=C(WOOD))
    d.rectangle((104, 70, 159, 77), fill=C(WOOD_D), outline=C(INK))
    d.rectangle((106, 72, 159, 75), fill=C("#f8f0e0"))
    for x in range(108, 160, 3):
        d.line((x, 72, x, 75), fill=C(INK))
    d.rectangle((120, 52, 148, 66), fill=C("#f8f0e0"), outline=C(INK))       # sheet music
    for y in (55, 58, 61, 64):
        d.line((123, y, 145, y), fill=C(WOOD_D))
    # Guitar case leaning by the piano.
    d.polygon([(92, 103), (96, 60), (101, 60), (105, 103)], fill=C("#282830"), outline=C(INK))
    d.rectangle((97, 52, 100, 60), fill=C("#282830"), outline=C(INK))
    # Festival poster.
    d.rectangle((66, 16, 93, 46), fill=C("#f8f0e0"), outline=C(WOOD_D))
    d.rectangle((69, 19, 90, 30), fill=C("#405090"))
    for sx, sy in ((72, 22), (80, 26), (86, 21), (76, 28)):
        image.putpixel((sx, sy), C(SNOW_W))
    for y in (34, 38, 42):
        d.line((70, y, 89, y), fill=C(WALL_D))
    return quantize(image)


def bg_apartment() -> Image.Image:
    """Claude's flat: a lamp, a shelf of records, the window."""
    WALL, WALL_D, WALL_L = "#705868", "#503848", "#987880"
    SOFA, SOFA_D, SOFA_L = "#386068", "#203840", "#508088"
    RED, RED_D, CREAM, BLUE = "#a04848", "#602830", "#f8f0e0", "#405090"
    image = Image.new("RGB", (160, 144), C(WALL))
    d = ImageDraw.Draw(image)
    glow(image, 28, 34, 44, WALL_L, 0.9)
    glow(image, 28, 34, 22, LAMP, 0.5)
    # Floor lamp.
    d.polygon([(20, 24), (36, 24), (40, 42), (16, 42)], fill=C(LAMP))
    d.line((16, 42, 40, 42), fill=C(LAMP_D))
    d.rectangle((27, 43, 28, 96), fill=C(INK))
    # Window on the right: night, snow, curtains half drawn.
    d.rectangle((104, 8, 151, 63), fill=C(NIGHT2), outline=C(INK))
    snow(image, 21, 40, (106, 10, 150, 58), [SNOW_W, SNOW_B], big=0.3)
    d.rectangle((127, 9, 128, 62), fill=C(INK))
    d.rectangle((105, 35, 150, 36), fill=C(INK))
    d.rectangle((105, 59, 150, 62), fill=C(SNOW_W))
    d.rectangle((96, 8, 111, 71), fill=C(RED))
    d.rectangle((144, 8, 159, 71), fill=C(RED))
    for x in (99, 103, 107, 147, 151, 155):
        d.line((x, 9, x, 71), fill=C(RED_D))
    d.rectangle((96, 4, 159, 7), fill=C(INK))
    # Record shelf: the album that never got finished would have gone here.
    d.rectangle((48, 32, 95, 55), fill=C(INK))
    for i, color in enumerate([RED, CREAM, BLUE, CREAM, RED, BLUE, CREAM, CREAM, RED, BLUE, CREAM, RED, BLUE, CREAM]):
        x = 50 + i * 3
        d.rectangle((x, 38 if i % 4 else 35, x + 1, 52), fill=C(color))
    # Sofa along the bottom.
    d.rectangle((0, 80, 159, 143), fill=C(SOFA))
    d.rectangle((0, 80, 159, 82), fill=C(SOFA_L))
    d.rectangle((0, 101, 159, 103), fill=C(SOFA_D))
    for x in (52, 106):
        d.line((x, 83, x, 100), fill=C(SOFA_D))
    blend(image, (0, 104, 160, 144), SOFA_D, 0.5)
    d.rectangle((60, 88, 83, 99), fill=C(LAMP_D), outline=C(SOFA_D))            # cushion
    d.rectangle((27, 80, 28, 96), fill=C(INK))
    return quantize(image)


SLATE, RAIL, STEEL, SLEEPER, CONCRETE = "#404858", "#181820", "#8890a8", "#302820", "#687088"
LIGHT = "#4060a8"


def _platform(image, d, sky_until=104, town_lights=True):
    vgrad(image, (0, 0, 160, sky_until), [NIGHT1, NIGHT1, NIGHT2, NIGHT2])
    if sky_until < 104:
        d.rectangle((0, sky_until, 159, 103), fill=C(NIGHT2))
    # Far side of the tracks: the town, a few lit windows.
    rng = random.Random(5)
    x = 0
    while x < 160:
        w, h = rng.randrange(10, 22), rng.randrange(8, 24)
        d.rectangle((x, 88 - h, x + w - 2, 96), fill=C(NIGHT0))
        for _ in range(rng.randrange(0, 4)):
            wx, wy = x + 2 + rng.randrange(max(1, w - 5)), 90 - h + rng.randrange(max(1, h - 4))
            if wx < 160 and town_lights:
                image.putpixel((wx, wy), C(LAMP_D))
        x += w
    # Platform edge, tactile strip, track bed.
    d.rectangle((0, 96, 159, 119), fill=C(CONCRETE))
    d.rectangle((0, 96, 159, 99), fill=C(SNOW_W))
    blend(image, (0, 100, 160, 104), SNOW_W, 0.4)
    d.rectangle((0, 108, 159, 110), fill=C(LAMP_D))
    d.rectangle((0, 120, 159, 143), fill=C(RAIL))
    d.rectangle((0, 120, 159, 121), fill=C(SLATE))
    for y in (128, 138):
        d.line((0, y, 159, y), fill=C(STEEL))
    for x in range(4, 160, 12):
        d.rectangle((x, 124, x + 3, 143), fill=C(SLEEPER))
    # Canopy.
    d.rectangle((0, 0, 159, 7), fill=C(NIGHT0))
    d.rectangle((0, 6, 159, 7), fill=C(SLATE))


def _hanging_lamp(image, d, x):
    d.rectangle((x - 1, 8, x, 12), fill=C(SLATE))
    d.rectangle((x - 5, 12, x + 4, 14), fill=C(SLATE))
    d.rectangle((x - 3, 15, x + 2, 16), fill=C(LAMP))


FLOOR_PALETTE = [CONCRETE, SNOW_W, LAMP_D, NIGHT0]
TRACK_PALETTE = [RAIL, SLATE, STEEL, SLEEPER]


def bg_platform() -> Image.Image:
    """The last train platform, February."""
    image = Image.new("RGB", (160, 144))
    d = ImageDraw.Draw(image)
    _platform(image, d)
    sky = [NIGHT1, NIGHT2]
    cone(image, (124, 17), 64, 22, LIGHT, 0.55, only=sky)
    glow(image, 124, 17, 8, LAMP, 0.8, only=sky + [LIGHT])
    _hanging_lamp(image, d, 124)
    d.rectangle((16, 24, 47, 39), fill=C(NIGHT0), outline=C(SLATE))    # station sign
    stamp_text(image, "LAST", 21, 28, SNOW_W)
    d.rectangle((6, 80, 46, 82), fill=C(SLATE))                        # bench
    d.rectangle((6, 72, 46, 73), fill=C(SLATE))
    for bx in (8, 43):
        d.rectangle((bx, 72, bx + 1, 95), fill=C(SLATE))
    d.rectangle((6, 78, 46, 79), fill=C(SNOW_W))
    snow(image, 9, 150, (0, 9, 160, 96), [SNOW_W], only=sky + [LIGHT])
    return quantize(image, palettes=[
        [NIGHT1, NIGHT2, SNOW_W, LIGHT],          # sky
        [NIGHT0, NIGHT2, LAMP_D, SNOW_W],         # the town
        [NIGHT0, SLATE, SNOW_W, NIGHT1],          # canopy, sign
        [LAMP, SLATE, NIGHT1, LIGHT],             # lamp
        FLOOR_PALETTE, TRACK_PALETTE,
        [SLATE, NIGHT2, SNOW_W, NIGHT0],          # bench
    ])


def bg_kiss() -> Image.Image:
    """Two people who should not be holding each other, and the train leaving."""
    image = Image.new("RGB", (160, 144))
    d = ImageDraw.Draw(image)
    _platform(image, d, sky_until=28, town_lights=False)
    sky = [NIGHT1, NIGHT2]
    glow(image, 80, 17, 9, LAMP, 0.9, only=sky)
    _hanging_lamp(image, d, 80)
    # The last train pulling out on the right: a row of lit windows.
    d.rectangle((120, 56, 159, 95), fill=C(NIGHT0))
    d.rectangle((120, 56, 159, 57), fill=C(SLATE))
    for x in range(124, 160, 11):
        d.rectangle((x, 64, x + 6, 76), fill=C(LAMP))
    d.rectangle((120, 84, 159, 85), fill=C(SLATE))
    # The two of them under the lamp, drawn large: him on the left with his
    # head bowed over hers, her face hidden against his coat.
    COAT, HAIR_M = "#283048", "#503020"
    d.polygon([(57, 54), (78, 50), (82, 95), (54, 95)], fill=C(COAT))      # his coat
    d.ellipse((62, 30, 78, 48), fill=C(SKIN))                              # his head
    d.pieslice((61, 29, 79, 49), 150, 330, fill=C(HAIR_M))
    d.rectangle((62, 30, 70, 42), fill=C(HAIR_M))
    d.polygon([(78, 56), (97, 58), (102, 95), (80, 95)], fill=C(I_PALE))   # her coat
    d.ellipse((76, 38, 92, 56), fill=C(I_HAIR))                            # her head, turned away
    d.polygon([(82, 44), (94, 46), (99, 86), (88, 88)], fill=C(I_HAIR))    # her hair down her back
    d.rectangle((76, 46, 78, 52), fill=C(SKIN))                            # a sliver of her cheek
    d.polygon([(62, 60), (92, 66), (92, 73), (62, 68)], fill=C(COAT))      # his arm around her
    d.rectangle((90, 66, 94, 72), fill=C(SKIN))                            # his hand
    d.polygon([(80, 62), (70, 58), (70, 54), (80, 58)], fill=C(I_PALE))    # her hand on his chest
    d.line((89, 52, 93, 84), fill=C(NIGHT2))                               # strands
    snow(image, 4, 200, (0, 9, 160, 96), [SNOW_W], big=0.25, only=sky)
    return quantize(image, palettes=[
        [NIGHT1, NIGHT2, SNOW_W, NIGHT0],         # sky and town
        [NIGHT0, SLATE, LAMP, NIGHT1],            # canopy, lamp, train
        FLOOR_PALETTE, TRACK_PALETTE,
        [NIGHT2, COAT, HAIR_M, SKIN],             # him
        [NIGHT2, I_HAIR, I_PALE, SKIN],           # her
        [COAT, I_PALE, I_HAIR, SKIN],             # where they overlap
    ])


def bg_airport() -> Image.Image:
    """Gate 14 at dawn."""
    image = Image.new("RGB", (160, 144))
    d = ImageDraw.Draw(image)
    vgrad(image, (0, 0, 160, 80), ["#283060", "#584878", "#a05878", "#e88868", "#f8d090"])
    FRAME, FLOOR = "#101020", "#303048"
    # Tarmac and the aircraft.
    d.rectangle((0, 80, 159, 95), fill=C("#383850"))
    d.rectangle((0, 80, 159, 80), fill=C("#f8d090"))
    for x in range(6, 160, 14):
        image.putpixel((x, 88), C(LAMP))
    plane = C("#181830")
    d.polygon([(64, 66), (150, 60), (159, 62), (159, 74), (70, 74)], fill=plane)      # fuselage
    d.polygon([(64, 66), (56, 70), (70, 74)], fill=plane)                               # nose
    d.polygon([(132, 60), (146, 34), (154, 34), (150, 60)], fill=plane)                 # tail fin
    d.polygon([(96, 72), (124, 72), (136, 82), (118, 82)], fill=plane)                  # wing
    d.rectangle((92, 78, 94, 84), fill=plane)
    d.rectangle((126, 78, 128, 84), fill=plane)
    for x in range(74, 130, 6):
        image.putpixel((x, 67), C("#f8d090"))
    # Window wall.
    for x in (0, 52, 106, 158):
        d.rectangle((x, 0, x + 1, 95), fill=C(FRAME))
    d.rectangle((0, 0, 159, 3), fill=C(FRAME))
    d.rectangle((0, 44, 159, 45), fill=C(FRAME))
    # Departure board.
    d.rectangle((8, 8, 47, 34), fill=C(FRAME), outline=C("#584878"))
    stamp_text(image, "VIENNA", 11, 11, LAMP)
    stamp_text(image, "06:00", 11, 22, "#e88868")
    # Floor and a row of seats.
    d.rectangle((0, 96, 159, 143), fill=C(FLOOR))
    d.rectangle((0, 96, 159, 97), fill=C(FRAME))
    blend(image, (0, 100, 160, 124), "#584878", 0.25)
    for x in range(4, 160, 26):
        d.rectangle((x, 106, x + 20, 122), fill=C(FRAME))
        d.rectangle((x + 2, 108, x + 18, 116), fill=C("#584878"))
        d.rectangle((x + 2, 123, x + 3, 132), fill=C(FRAME))
        d.rectangle((x + 17, 123, x + 18, 132), fill=C(FRAME))
    return quantize(image)


def bg_card(lines: list[tuple[str, int, int]], seed: int) -> Image.Image:
    """A title card on the snow: (text, y, scale) per line."""
    image = bg_snow(seed, 110)
    for message, y, scale in lines:
        centered(image, message, y, SNOW_W, scale=scale, shadow="#3858a8" if scale > 1 else None)
    return quantize(image)


# --------------------------------------------------------------- portraits --
SKIN = "#f8d8b8"
TEAR = "#70b8f8"
N_HAIR, N_DARK, N_CREAM, N_RED, N_PINK = "#d08048", "#482018", "#f8f0e0", "#d84848", "#f08888"
I_HAIR, I_DARK, I_PALE = "#4860b0", "#181830", "#d0d8f0"

# Sprite palettes, [light, mid, dark]. Each 8x16 cell of a portrait is drawn
# with the colours of exactly one of these.
SPRITE_PALETTES = [
    ("Noelle Head", [SKIN, N_HAIR, N_DARK]),
    ("Noelle Coat", [N_CREAM, N_RED, N_DARK]),
    ("Noelle Blush", [SKIN, N_PINK, N_DARK]),
    ("Noelle Tears", [SKIN, TEAR, N_DARK]),
    ("Iris Head", [SKIN, I_HAIR, I_DARK]),
    ("Iris Coat", [I_PALE, I_HAIR, I_DARK]),
    ("Iris Tears", [SKIN, TEAR, I_DARK]),
]
CLEAR = (255, 0, 255)


def _stamp(image, rows, x, y, legend, mirror=False):
    for j, row in enumerate(rows):
        row = row[::-1] if mirror else row
        for i, ch in enumerate(row):
            if ch != ".":
                image.putpixel((x + i, y + j), C(legend[ch]))


def _face(d, skin):
    """Shared face shape: forehead under the fringe down to the chin at y=47."""
    d.polygon([(13, 24), (34, 24), (34, 37), (33, 40), (30, 44), (27, 46), (25, 47), (22, 47), (20, 46), (17, 44),
               (14, 40), (13, 37)], fill=C(skin))


EYES = {
    # Left eye (the outer corner is on the left), 6 wide and 6 tall. The right
    # eye is the mirror image with the highlight kept on the same side.
    "open": [".DDDD.", "DDDDDD", ".LLDD.", ".LDDD.", ".MMMM.", "..MM.."],
    "sharp": ["DD....", ".DDDDD", ".LLDD.", ".DDDD.", "..MMM.", "......"],
    "down": ["......", ".DDDD.", "DDDDDD", ".LLDD.", ".MMMM.", "......"],
    "happy": ["......", "......", "..DD..", ".D..D.", "D....D", "......"],
    "shut": ["......", "......", "......", "D....D", ".DDDD.", "......"],
}
MOUTHS = {
    "flat": [".DD."],
    "smile": ["D..D", ".DD."],
    "grin": ["DDDD", "DMMD", ".DD."],
    "frown": [".DD.", "D..D"],
    "open": [".DD.", "DMMD", ".DD."],
    "small": [".D.."],
}
BROWS = {
    # height of each of the five brow pixels, outer end first (0 = top row)
    "flat": [0, 0, 0, 0, 0],
    "sad": [1, 1, 0, 0, 0],
    "angry": [0, 0, 0, 1, 1],
}


def _eye(image, rows, x, y, legend, right=False):
    for j, row in enumerate(rows):
        if right:
            row = row[::-1]
            if "L" in row:                      # keep the highlight on the left of the iris
                k = row.index("L")
                first = min(i for i, ch in enumerate(row) if ch in "LM")
                row = list(row)
                row[k] = "M"
                row[first] = "L"
                row = "".join(row)
        for i, ch in enumerate(row):
            if ch != ".":
                image.putpixel((x + i, y + j), C(legend[ch]))


def _expression(image, eyes, mouth, brows, legend, tears=False, blush=False):
    """Eyes, brows and mouth. Everything stays inside x 16-31, y 32-47 so an
    expression only changes two sprite tiles; hair showing behind the jaw in
    those tiles is darkened into shadow so the tiles need only three colours."""
    skin = C(SKIN)
    for y in range(32, 48):
        for x in range(16, 32):
            if image.getpixel((x, y)) not in (skin, CLEAR):
                image.putpixel((x, y), C(legend["D"]))
    _eye(image, EYES[eyes], 16, 34, legend)
    _eye(image, EYES[eyes], 26, 34, legend, right=True)
    brow_color = C(legend["D"] if tears else legend["M"])
    for i, lift in enumerate(BROWS[brows]):
        image.putpixel((16 + i, 32 + lift), brow_color)
        image.putpixel((31 - i, 32 + lift), brow_color)
    rows = MOUTHS[mouth]
    _stamp(image, rows, 22, 43 if len(rows) > 1 else 44, legend)
    if blush:
        for x in (16, 17, 18, 29, 30, 31):
            image.putpixel((x, 41), C(legend["M"]))
        for x in (17, 30):
            image.putpixel((x, 40), C(legend["M"]))
    if tears:
        for x in (17, 30):
            for y in range(40, 46):
                image.putpixel((x, y), C(legend["M"]))
            image.putpixel((x + (1 if x < 24 else -1), 45), C(legend["M"]))
            image.putpixel((x, 46), C(legend["M"]))


def _noelle_base() -> Image.Image:
    image = Image.new("RGB", (48, 96), CLEAR)
    d = ImageDraw.Draw(image)
    H, D, S = C(N_HAIR), C(N_DARK), C(SKIN)
    # Bob: back of the hair, then the face, then the fringe over it.
    d.ellipse((8, 11, 39, 44), fill=H, outline=D)
    d.polygon([(8, 28), (39, 28), (39, 44), (36, 47), (30, 47), (17, 47), (11, 47), (8, 44)], fill=H, outline=D)
    _face(d, SKIN)
    d.polygon([(12, 22), (35, 22), (35, 31), (33, 27), (31, 31), (29, 26), (26, 30), (23, 26), (20, 31), (18, 27),
               (15, 31), (13, 28), (12, 31)], fill=H)
    d.line((12, 28, 12, 44), fill=H)
    d.line((13, 31, 13, 40), fill=H)
    d.line((35, 28, 35, 44), fill=H)
    d.line((34, 31, 34, 40), fill=H)
    for x, y0, y1 in ((20, 24, 30), (26, 23, 29), (31, 24, 30), (15, 25, 30)):       # fringe strands
        d.line((x, y0, x, y1), fill=D)
    d.arc((13, 14, 34, 26), 200, 340, fill=S)                                          # shine
    d.line((11, 34, 11, 45), fill=D)
    d.line((36, 34, 36, 45), fill=D)
    # Scarf.
    R, CR = C(N_RED), C(N_CREAM)
    d.polygon([(4, 62), (9, 57), (38, 57), (43, 62), (45, 95), (2, 95)], fill=CR, outline=D)  # coat
    d.polygon([(12, 48), (35, 48), (38, 52), (38, 59), (9, 59), (9, 52)], fill=R, outline=D)
    d.line((11, 53, 36, 53), fill=D)
    d.polygon([(27, 58), (35, 58), (36, 76), (28, 76)], fill=R, outline=D)                  # scarf tail
    for x in (30, 32, 34):
        d.line((x, 77, x, 78), fill=R)
    d.line((31, 60, 31, 73), fill=D)
    # Coat details: sleeves, front, toggles, pockets.
    d.line((10, 66, 9, 95), fill=D)
    d.line((37, 66, 38, 95), fill=D)
    d.line((22, 60, 22, 95), fill=D)
    for y in (66, 76, 86):
        d.rectangle((18, y, 21, y + 1), fill=R)
        d.point((17, y), fill=D)
    d.line((13, 84, 18, 84), fill=D)
    d.line((27, 84, 34, 84), fill=D)
    return image


def noelle() -> list[Image.Image]:
    """Frames: neutral, smile, sad, tearful smile, crying."""
    legend = {"D": N_DARK, "M": N_HAIR, "L": SKIN}
    blush = {"D": N_DARK, "M": N_PINK, "L": SKIN}
    tears = {"D": N_DARK, "M": TEAR, "L": SKIN}
    frames = []
    for eyes, mouth, brows, look, flags in (
        ("open", "smile", "flat", legend, {}),
        ("happy", "grin", "flat", blush, {"blush": True}),
        ("down", "small", "sad", legend, {}),
        ("shut", "smile", "sad", tears, {"tears": True}),
        ("shut", "frown", "sad", tears, {"tears": True}),
    ):
        image = _noelle_base()
        _expression(image, eyes, mouth, brows, look, **flags)
        frames.append(image)
    return frames


def _iris_base() -> Image.Image:
    image = Image.new("RGB", (48, 96), CLEAR)
    d = ImageDraw.Draw(image)
    H, D, S, P = C(I_HAIR), C(I_DARK), C(SKIN), C(I_PALE)
    # Long straight hair behind everything.
    d.ellipse((8, 10, 39, 44), fill=H, outline=D)
    d.polygon([(8, 27), (39, 27), (42, 86), (36, 90), (11, 90), (5, 86)], fill=H, outline=D)
    # Coat over the hair at the front.
    d.polygon([(6, 62), (12, 56), (35, 56), (41, 62), (44, 95), (3, 95)], fill=P, outline=D)
    d.polygon([(17, 48), (30, 48), (32, 57), (15, 57)], fill=P, outline=D)                 # high collar
    d.line((18, 52, 29, 52), fill=D)
    d.polygon([(15, 57), (23, 57), (23, 74)], fill=H, outline=D)                           # lapels
    d.polygon([(32, 57), (24, 57), (24, 74)], fill=H, outline=D)
    d.line((23, 74, 23, 95), fill=D)
    for y in (79, 88):
        d.point((26, y), fill=D)
        d.point((27, y), fill=D)
    d.line((11, 66, 10, 95), fill=D)
    d.line((36, 66, 37, 95), fill=D)
    # Hair falling forward over each shoulder.
    d.polygon([(8, 44), (14, 44), (15, 80), (12, 86), (8, 82)], fill=H, outline=D)
    d.polygon([(39, 44), (33, 44), (32, 80), (35, 86), (39, 82)], fill=H, outline=D)
    d.line((11, 48, 11, 80), fill=D)
    d.line((36, 48, 36, 80), fill=D)
    _face(d, SKIN)
    # Straight fringe, cut level, and the side locks.
    d.polygon([(12, 21), (35, 21), (35, 30), (12, 30)], fill=H)
    d.line((12, 31, 35, 31), fill=D)
    for x in (17, 22, 27, 31):
        d.line((x, 25, x, 30), fill=D)
    d.rectangle((12, 31, 14, 46), fill=H)
    d.rectangle((33, 31, 35, 46), fill=H)
    d.line((15, 32, 15, 43), fill=D)
    d.line((32, 32, 32, 43), fill=D)
    d.arc((12, 13, 35, 25), 200, 340, fill=S)                                              # shine
    return image


def iris() -> list[Image.Image]:
    """Frames: neutral, that smile, looking away, furious tears, tearful smile."""
    legend = {"D": I_DARK, "M": I_HAIR, "L": SKIN}
    tears = {"D": I_DARK, "M": TEAR, "L": SKIN}
    frames = []
    for eyes, mouth, brows, look, flags in (
        ("sharp", "flat", "flat", legend, {}),
        ("happy", "smile", "flat", legend, {}),
        ("down", "small", "sad", legend, {}),
        ("sharp", "open", "angry", tears, {"tears": True}),
        ("shut", "smile", "sad", tears, {"tears": True}),
    ):
        image = _iris_base()
        _expression(image, eyes, mouth, brows, look, **flags)
        frames.append(image)
    return frames


# The four colours GB Studio expects in a sprite sheet.
SPRITE_INDEX = [(224, 248, 207), (134, 192, 108), (7, 24, 33)]
SPRITE_CLEAR = (101, 255, 0)


def to_sprite(frames: list[Image.Image], allowed: list[int], name: str = ""):
    """Convert full-colour frames into a GB Studio sprite sheet plus, for each
    frame, the palette slot of every 8x16 cell (None for an empty cell)."""
    w, h = frames[0].size
    sheet = Image.new("RGB", (w * len(frames), h), SPRITE_CLEAR)
    slots = []
    for f, frame in enumerate(frames):
        frame_slots = {}
        for cy in range(h // 16):
            for cx in range(w // 8):
                pixels = [(i, j, frame.getpixel((cx * 8 + i, cy * 16 + j))) for j in range(16) for i in range(8)]
                used = {c for _, _, c in pixels if c != CLEAR}
                if not used:
                    frame_slots[cx, cy] = None
                    continue

                def cost(slot):
                    colors = [C(c) for c in SPRITE_PALETTES[slot][1]]
                    return sum(min(_dist(c, q) for q in colors) for _, _, c in pixels if c != CLEAR)
                slot = min(allowed, key=cost)
                if cost(slot):
                    print(f"  {name} frame {f} cell ({cx},{cy}): colours do not fit one palette; snapped")
                colors = [C(c) for c in SPRITE_PALETTES[slot][1]]
                for i, j, c in pixels:
                    if c != CLEAR:
                        index = min(range(3), key=lambda k: _dist(c, colors[k]))
                        sheet.putpixel((f * w + cx * 8 + i, cy * 16 + j), SPRITE_INDEX[index])
                frame_slots[cx, cy] = slot
        slots.append(frame_slots)
    return sheet, slots


def preview(frames: list[Image.Image], backdrop=(96, 104, 136)) -> Image.Image:
    w, h = frames[0].size
    out = Image.new("RGB", (w * len(frames), h), backdrop)
    for i, frame in enumerate(frames):
        for y in range(h):
            for x in range(w):
                c = frame.getpixel((x, y))
                if c != CLEAR:
                    out.putpixel((i * w + x, y), c)
    return out


BACKGROUNDS = {
    "Title": bg_title, "Snow": bg_snow, "Practice Room": bg_room, "Apartment": bg_apartment,
    "Platform": bg_platform, "The Last Train": bg_kiss, "Gate 14": bg_airport,
}

if __name__ == "__main__":
    import sys
    from pathlib import Path
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    names = list(BACKGROUNDS)
    board = Image.new("RGB", (160 * 4, 144 * 2), (40, 40, 40))
    for i, name in enumerate(names):
        picture = BACKGROUNDS[name]()
        print(f"{name}: {len(picture.info['palettes'])} palettes, {picture.info['snapped']} tiles repainted")
        board.paste(picture, ((i % 4) * 160, (i // 4) * 144))
    board.resize((board.width * 2, board.height * 2), Image.NEAREST).save(out / "backgrounds.png")
    faces = Image.new("RGB", (240, 192), (96, 104, 136))
    faces.paste(preview(noelle()), (0, 0))
    faces.paste(preview(iris()), (0, 96))
    faces.resize((240 * 4, 192 * 4), Image.NEAREST).save(out / "portraits.png")
    zoom = Image.new("RGB", (5 * 32, 2 * 44), (96, 104, 136))
    for row, who in enumerate((noelle(), iris())):
        for i, frame in enumerate(who):
            zoom.paste(preview([frame]).crop((8, 8, 40, 52)), (i * 32, row * 44))
    zoom.resize((zoom.width * 6, zoom.height * 6), Image.NEAREST).save(out / "faces.png")
    font = font_image()
    font.resize((512, 448), Image.NEAREST).save(out / "font.png")
