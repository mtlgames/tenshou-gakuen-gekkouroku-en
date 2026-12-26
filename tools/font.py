"""The English font: proportional Latin glyphs in the half-width cells of sce24i24.gf (docs/re/font.md).

glyphs() -> ({code: 288 glyph bytes}, 128 widths in pixels). The engine patch (asm/text.asm) moves by those widths.
"""
import functools
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
FONT, SIZE = ROOT / "fonts/PT_Serif-Web-Bold.ttf", 20
NAME = "sce24i24.gf"
CELL = 24
BASELINE = 20       # of the original Latin glyphs
LEFT = 1            # room for the outline
DIGIT = CELL // 2   # digits keep the original half-cell advance, so number columns stay aligned
SPACE = 6
HEADER = 16
FIRST_GLYPH = 94 * 94 - 0x21  # glyph index = this + ASCII code

# Palette 0 of tensho.ct as (grey, alpha of 128).
CLUT = [(0, 0), (2, 32), (5, 56), (9, 94), (16, 124), (40, 128), (67, 128), (87, 128), (118, 128), (138, 128),
        (157, 128), (177, 128), (194, 128), (208, 128), (230, 128), (249, 128)]


@functools.cache
def index(ink, halo):
    """Palette index nearest to white ink of this coverage over a dark outline of that coverage (0-255 each)."""
    alpha = 128 * max(ink, halo) / 255
    return min(range(16), key=lambda i: ((CLUT[i][0] - ink) / 255) ** 2 + ((CLUT[i][1] - alpha) / 128) ** 2)


def draw(font, char):
    """(24x24 palette indices, advance) of one character."""
    advance = round(font.getlength(char) + 0.4)
    x = LEFT
    if char.isdigit():
        x += (DIGIT - advance) // 2
        advance = DIGIT
    ink = Image.new("L", (CELL, CELL))
    ImageDraw.Draw(ink).text((x, BASELINE), char, 255, font, anchor="ls")
    halo = ink.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    return [index(a, b) for a, b in zip(ink.tobytes(), halo.tobytes())], advance


@functools.cache
def glyphs():
    font = ImageFont.truetype(str(FONT), SIZE)
    out, widths = {}, [DIGIT] * 128
    for code in range(0x21, 0x7F):
        px, widths[code] = draw(font, chr(code))
        out[code] = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    widths[0x20] = SPACE
    return out, tuple(widths)


def patch(data):
    """sce24i24.gf with the English glyphs."""
    out = bytearray(data)
    for code, raw in glyphs()[0].items():
        at = HEADER + (FIRST_GLYPH + code) * len(raw)
        out[at:at + len(raw)] = raw
    return bytes(out)


def widths():
    return glyphs()[1]


@functools.lru_cache(100000)
def measure(text):
    """Width in pixels of one line as asm/text.asm draws it: a line with no Latin letter keeps half cells."""
    latin = any(c.isascii() and c.isalpha() for c in text)
    return sum((widths()[ord(c)] if latin else CELL // 2) if c < "\x80" else CELL for c in text)
