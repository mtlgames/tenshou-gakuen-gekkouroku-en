# Text

## Encoding

- cp932 (Shift-JIS). No custom table, no compression beyond the sector obfuscation (`archive.md`). Verified: scripts
  decode to readable Japanese.
- Single bytes: the glyph lookup (0x10D1D4, 0x10D2EC) draws 0x21-0x7E as the half-width glyphs at
  `8836 + c - 0x21`, 0xA1-0xDF as half-width kana (guess from the code: confirm in game in phase 5).
- Ruby in running text: `(rubi@reading@n)` before the n kanji it annotates. `0A` is a line break.

## Script bytecode (verified: `tools/scr.py`, `tests/test_scr.py`)

`"OBJ\0"`, u32 file size, commands from offset 8. An opcode is 1-3 bytes; zero bytes between commands are skipped.
Handler table at 0x1D9BA0 (`{u32 opcode, u32 handler, 0}`), dispatch at 0x1337F0; handlers read their arguments
with `0x140378(ctx, format)` (`1 m` u8, `i w t l` u16, `4` u32, `s` u16 length + bytes). All 746 shipped scripts
and the 131 `btl/scr` ones parse; over 30000 relative jumps land on commands. 8 developer files
(`adv_test`, `clear_test`, `iroiro_test`, `person`, `run_test`, `script_t*`) use older layouts and do not.

| Opcode | What |
|---|---|
| `01 s` | message text (18888 of the 19945 unique Japanese strings) |
| `03 s` | voice file name |
| `13 l` / `14 l` | goto / call, s16 from the end of the command |
| `12 w1tl`, `1100 sl`, `1101 w1tsl`, `1102 l`, `5e llllllll`, `10`, `96`, `97` | conditional jumps, choices, jump tables |
| `6a 1s`, `3100-3102 s41`, `78 1s`, `2c04/2c05 i14s1` | other commands with Japanese strings (names, captions) |
| `25xx`, `23xx` | pictures: `s` is a `.tm2` name |

`sl` in `1100`/`1101`: the string is a choice label, `l` its target.

## Where the other text lives (surveyed, extractors are phase 4)

| Source | Format | About |
|---|---|---|
| `scr/dat/*.dat`, `btl/scr/*.dat` | bytecode above | ~331k unique characters; battle scripts 36k |
| `btl/map/*.btl` | `BTL\0`, counts, u32 length (with NUL) + string | 46 maps with Japanese: titles, conditions |
| `btl/skl/*.skl` | u32 offset header, NUL strings (skill and animation names, dev paths) | 579 files |
| `btl/prm/sys*.dat` | fixed records with names | characters, items, skills |
| `scr/gekkou/*_NN.bin`, `scr/mini/gg/gg.bin`, `scr/opt/option.bin`, `scr/img/embed.bin` | CRLF CSV, first row = column names (the prequel looks columns up by name: keep them) | album, people, terms, BGM, SE, options |
| `SLPM_669.06` | NUL-terminated strings, file 0xC9000-0xE7E50 (~1500 candidates, includes dev messages) | menus, system messages, save messages |

Not text: Shift-JIS-looking bytes in `btl/direc/*.bin`, `*.spk`, `*.pck` are pixel data (guess).

## Pointers

Nothing points into a script from outside: jumps are relative and archive entries carry offset and size, so a
rebuilt script moves freely (s16 limit: `archive.md`). Inside one, every `l` argument is relative to the byte after
it, and the u32 size at offset 4 follows the length.

## Extraction (`tools/extract.py`, `tests/test_extract.py`; verified: roundtrip and coverage)

`script/<group>/*.json`: 44287 strings (22019 unique, ~495k characters). Entry: id = file offset in hex, kind,
speaker (voice file code, `0805m0160bog` -> `bog`), jp, en.

- Scripts: one entry per message window: consecutive `01` text with `6a N reading` (`[r:N:..]`) and `60`/`61`
  name inserts (`[c:hex]`) between them. `[+]` marks two adjacent `01` commands. A jump target splits a window.
  - `[c:60NN00]` (verified in game: 04, 05): hero's family name 00, given name 01, nickname 02 (guess), coins won 03,
    prize 04, chosen map place 05.
  - `[c:61NN00]`: what character NN calls the hero: one of his names + a fixed ending (くん, 先輩), both from
    `embed.bin` by how much NN likes him (verified: a name with its ending prints; name 3 is the full name, which only
    Nasuno, 12, uses: `asm/text.asm` puts it as "given family"). NN = the characters in the
    file's order, from 1 (guess). So the line must read well with a family name, a given name or a nickname there.
- `btl/map/*.btl`: every Japanese string is u32 length + string + NUL, no other length or offset field (verified: the
  marker build's longer titles and conditions show).
- `btl/prm/sys*.dat`: `records x size` bytes, then string pools. sysitm: 300 x 30, u16 name-pool size, names, descs;
  sysskl: 1000 x 24, same; syschr: 100 x 88, names only. Record +0 is the name's u16 offset in its pool, +2 the
  desc's. `sysunt.dat`, `seityou.bin`: no text.
- CSV (`scr/gekkou`, `gg.bin`, `option.bin`, `embed.bin`): row 0 is column names (left alone), quoted fields hold
  bare LF. `embed.bin` column 0 is the surname used as a key (guess), left alone. Longer and newly quoted fields work
  (verified: marker build).
- Executable: NUL strings in 0xD6000-0xE7E50. `tools/exe.py` moves longer English to a new segment and repoints its
  uses; run it to list the few strings that can't move.

Not extracted on purpose:
- Name-entry character grid, executable ~0xC9000-0xD6000: needs an English name-entry screen (engine work).
- `btl/skl/*.skl`, `btl/eff/*.ee|skl`: effect-editor track names (guess: never drawn; skill names come from sysskl).
- Developer files: the 8 old-layout scripts, `test.dat`, `btl/prm/init.btl`; printf lines ending in LF that
  nothing points at.
