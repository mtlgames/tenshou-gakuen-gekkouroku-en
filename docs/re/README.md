# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers |
|---|---|
| `archive.md` | `OUT.BIN`/`VOICE.BIN`/`MOVIE.BIN` format and obfuscation, executable, free space |
| `text.md` | encoding, script bytecode, pointers, where each kind of text lives |
| `font.md` | the `.gf` fonts, drawing routines, text windows, backlog, hero's names |
| `graphics.md` | Japanese drawn as graphics or burned into video |
| `debug.md` | warp, string viewer, save format, script dispatcher addresses |

## Disc (verified: `iso9660.py list`, `tests/test_rom.py`)

DVD, 2048-byte sectors, SLPM-66906 (`SYSTEM.CNF`: `BOOT2 = cdrom0:\SLPM_669.06;1`, VER 1.01), mastered 2007-09-19
(budget reprint; the title screen says (c) 2006).

| LBA | Bytes | File |
|---|---|---|
| 292 | 57 | `SYSTEM.CNF` |
| 429 | 950100 | `SLPM_669.06` (ELF, plain) |
| 1090 | 642332672 | `OUT.BIN` |
| 314729 | 1908258816 | `VOICE.BIN` |
| 1246496 | 855046144 | `MOVIE.BIN` |

The rest is `IOPRP310.IMG` and the sound, pad and card modules in `MOD/`.
