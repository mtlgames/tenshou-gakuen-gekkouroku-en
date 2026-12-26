# Fonts

Rendered from the files (`work/sweep/fonts.png`); drawing routines not traced yet (phase 5).

| File in OUT.BIN | Layout | Glyphs |
|---|---|---|
| `sce24i24.gf` | 40-byte header, 24x24 4bpp (288 bytes), low nibble first | 8994: JIS X 0208 grid (8836), then 158 half-width (ASCII 0x21-0x7E, kana) |
| `sce12i12.gf`, `sce12i12k.gf` | 6736 bytes each | ruby kana (hiragana / katakana); cell layout not decoded |

The half-width ASCII is already in the game (a narrow Gothic, 12 px advance at size 24): English can be shown before
any engine work. Whether that is readable enough or needs a VWF and new glyphs is phase 5's decision. The prequel
added a proportional font in `asm/vwf.asm`; addresses differ, the approach carries over.

Glyph index for single bytes: `text.md`, Encoding.
