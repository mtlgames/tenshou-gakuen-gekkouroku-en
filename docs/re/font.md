# Fonts and text drawing

Not the prequel's engine: nothing of its `asm/` addresses or routines carries over, only the approach.

| File in OUT.BIN | Layout | Glyphs |
|---|---|---|
| `sce24i24.gf` | 16-byte header (byte 0 = size, byte 1 = kind), 24x24 4bpp (288 bytes), low nibble first | 8994: JIS X 0208 grid (8836), then 158 half-width: ASCII 0x21-0x7E at `8836 + c - 0x21`, kana |
| `sce12i12.gf`, `sce12i12k.gf` | same header, 12x12 (72 rounded up to 80 bytes) | ruby kana (hiragana / katakana) |
| `tensho.ct` | 16-colour palettes, 64 bytes each | palette index = `[gp-0x7D20]`, `(color@N)` |

English: `tools/font.py` draws PT Serif over the half-width ASCII glyphs; `asm/text.asm` makes every routine below use
their widths and has the rest (longer windows, three lines, name entry). What follows describes the original.

## Routines (verified by reading; `gp` is set at boot)

| Address | What |
|---|---|
| 0x10D208 (font, lead, trail) | glyph pointer; 0x10D128 = the index only |
| 0x10D520 (x, y, z, colour, kind, string) | draws a string, `0A` = new line of the font's size, space = half a cell; kind 0 = 24 px, 1 = 12 px ruby |
| 0x10D858 (x, y, z, colour, kind, format, ...) | the same with printf, 256-byte buffer; ~95 callers |
| 0x10D8E0 (x, y, z, kind, format, ...) | the same in the default colour 0x80808080 |
| 0x10D960 (x, y, z, colour, ruby, format, ...) | 24 px text with `(rubi@reading@n)` and `(color@n)`; ruby = 1 adds 24 px between lines |
| 0x10DD40 (kind) | font size; 0x10E4C8 (kind, string) | pixel width of a string |
| 0x1B83CC, 0x146688 | strlen; the second stops at `0A` too. Centring code multiplies them by 12 |
| 0x1B7FD8 | sprintf |

## Text windows (typed out character by character): 4 of 0xCA8 bytes at 0x1E61950

`+0` text object (0x2C): cells pointer, `+4` kind, `+8/+C` x, y, `+10/+14` pen, `+18/+1C` timer, limit, `+20` shown,
`+24` count, `+28` line gap. `+0x2C` 50 cells of 0x1C (0 lead, 1 trail, 4 x, 8 y, 0xC z, 0x10 colour, 0x11 kind,
0x14 on, 0x18 fade); `+0x5A4` ruby shown; `+0x5A8` 8 ruby text objects; `+0x728` 50 ruby cells; `+0xCA0/+0xCA4` counts.

| Address | What |
|---|---|
| 0x10E5B0 (window, x, y) | empty it; 0x10E108 sets a text object up, 0x10E190 (object, string) adds characters |
| 0x10E8C0 (window, string), 0x10E8E8 (window, reading, n), 0x10E680 (window, format) | add text, a reading, text with inline readings |
| 0x10EA88 / 0x10EBF8 / 0x10EC90 / 0x10ED20 | step, draw, finished?, show all |

Dialogue: window `[ctx+0x1EE0]`, x 152, y 340, two lines 48 px apart (24 for ruby).

## Backlog: `[ctx+0x1EEC]`

20 entries of 200 bytes (8 name, 192 text) in a ring; 0x1463E0 (ctx, bytes, n) appends with no check, 0x146470 closes
the entry, 0x146550 draws four entries 96 px apart. A page of dialogue, codes included, must stay under 191 bytes.

## Hero's names

0x1944E0 (0 family, 1 given, 2 nickname) -> pointer into the save block: 8, 8 and (at most) 16 bytes. Name entry keeps
its own copy at 0x1CF430: family +0, given +7, nickname +0xE, field +0x24, slot +0x40; 0x161470 types a character.
