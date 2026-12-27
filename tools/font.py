"""The English font: proportional Latin glyphs in the half-width cells of sce24i24.gf (docs/re/font.md).

Names too wide for their box use a second set, condensed, in the empty row 9 of the kanji grid (codes 85 40 ..).
The engine patch (asm/text.asm) moves by the widths."""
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
FIRST_CONDENSED = 8 * 94 - 0x20  # the same for the condensed letters: row 9 of the kanji grid is empty
NARROW = 0.6        # "Water Mizuchi" fits the 96 pixels of a character name, "Divine Hound Fuutenmaru" the 168 of a skill
PRIVATE = 0xE000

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


def draw_condensed(font, char):
    """The same at NARROW of the width; font is four times the size."""
    ink = Image.new("L", (8 * CELL, 4 * CELL))
    ImageDraw.Draw(ink).text((4 * LEFT, 4 * BASELINE), char, 255, font, anchor="ls")
    ink = ink.resize((round(2 * CELL * NARROW), CELL), Image.LANCZOS).crop((0, 0, CELL, CELL))
    halo = ink.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.GaussianBlur(0.7))
    return [index(a, b) for a, b in zip(ink.tobytes(), halo.tobytes())], round(font.getlength(char) / 4 * NARROW + 0.4)


@functools.cache
def glyphs():
    """{glyph index: bytes}, the widths of the ASCII characters and those of their condensed forms."""
    font, big = (ImageFont.truetype(str(FONT), size) for size in (SIZE, 4 * SIZE))
    out, widths, narrow = {}, [DIGIT] * 128, [DIGIT] * 128
    for code in range(0x21, 0x7F):
        px, widths[code] = draw(font, chr(code))
        out[FIRST_GLYPH + code] = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
        px, narrow[code] = draw_condensed(big, chr(code))
        out[FIRST_CONDENSED + code] = bytes(px[i] | px[i + 1] << 4 for i in range(0, len(px), 2))
    widths[0x20], narrow[0x20] = SPACE, round(SPACE * NARROW)
    return out, tuple(widths), tuple(narrow)


def patch(data):
    """sce24i24.gf with the English glyphs."""
    out = bytearray(data)
    for number, raw in glyphs()[0].items():
        at = HEADER + number * len(raw)
        out[at:at + len(raw)] = raw
    return bytes(out)


def widths():
    """Pixels of each ASCII character, then of its condensed form at 128 + code."""
    return glyphs()[1] + glyphs()[2]


def condensed(text):
    """The text in the condensed letters, written as private characters (extract.encode stores them)."""
    return "".join(chr(PRIVATE + ord(c)) for c in text)


def condensed_code(char):
    """The two bytes of a condensed letter: 85 40 + (ASCII - 0x20), without 85 7F."""
    trail = ord(char) - PRIVATE + 0x20
    return bytes((0x85, trail + (trail > 0x7E)))


@functools.lru_cache(100000)
def measure(text):
    """Width in pixels of one line as asm/text.asm draws it: a line with no Latin letter keeps half cells."""
    latin = any(c.isascii() and c.isalpha() for c in text)
    return sum((widths()[ord(c)] if latin else CELL // 2) if c < "\x80" else
               widths()[128 + ord(c) - PRIVATE] if PRIVATE < ord(c) < PRIVATE + 0x80 else CELL for c in text)
