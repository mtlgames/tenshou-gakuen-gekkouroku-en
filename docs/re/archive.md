# Disc, archives, free space

## Disc: see `README.md`

The executable opens `out.bin`, `voice.bin` and `movie.bin` through the ISO directory (names at ELF 0x1D6060-0x1D6070,
registered at 0x102608), so the files can move and grow (verified: an image with `test.dat` in OUT.BIN grown by 1 MB,
which shifts every later entry, VOICE.BIN and MOVIE.BIN, passed smoke and warps to a scene, battle, minigame and the
staff-roll movie; voice audio was not checked by ear).

## OUT.BIN / VOICE.BIN / MOVIE.BIN (verified: `tools/arc.py`, `tests/test_arc.py`)

Not the prequel's `ARC ` format. Everything, header and files, is obfuscated per 2048-byte sector:

    plain word[i] = cipher word[perm[i]] XOR (key + i)        i = 0..511

`perm` = 512 u32 in the executable at 0x1CBD08 (routine 0x102AD0). Header sectors use key 0x494F28EA; each file's
sectors use the key in its own entry.

Header (plain): u32 header sectors, u32 names offset, u32 count; count x (u32 name offset from the names, u32 byte
offset in the archive, u32 size, u32 key); NUL-terminated names. Data follows the header gapless, 2048-aligned, in
table order. Bytes past a file's size in its last sector are non-zero leftovers (`arc.read(..., whole=True)` keeps
them for the identity build). OUT.BIN 8128 files, VOICE.BIN 22249 (`*.vag`), MOVIE.BIN 85 (`*.pss`).

## Where OUT.BIN keeps things

| Folder | What |
|---|---|
| `scr/dat/` (754) | story and menu scripts (`text.md`) |
| `scr/bg/`, `scr/chr/`, `scr/face/`, `scr/obj/`, `scr/map/`, `scr/img/`, `scr/opt/`, `scr/mini/`, `scr/gekkou/` | adventure graphics, extras menu |
| `btl/scr/` (131), `btl/map/` (180), `btl/skl/` (579), `btl/prm/` | battle scripts, maps, skills, parameters |
| `btl/sys/`, `btl/direc/`, `btl/eff/`, `btl/pap/`, others | battle graphics |
| `title/`, `save/` | title and save screens |
| `sce24i24.gf`, `sce12i12.gf`, `sce12i12k.gf`, `tensho.ct` | fonts, palette (`font.md`) |

## Executable (verified: program header)

One segment: file 0x1000 -> 0x100000, filesz 0xE6C18, memsz 0x1DDF1EC (large bss). `address = file offset + 0xFF000`.
Plain ELF.

## Free space

- Disc: the image is 3.41 GB of a 4.7 GB DVD5, and archives are files found by name, so data can grow (~1.3 GB spare).
- Archive: rewritten whole (`arc.pack`), so entries have no fixed size. RAM limits for scripts and textures are
  unmeasured.
- Rebuild: `tools/build.py` (`dumps2iso` + `mkps2iso` 1.1.1) gives the original disc byte for byte with every archive
  repacked (verified: `tests/test_build.py`). UDF needs no fix-up, unlike the prequel.
- Scripts: jumps are signed 16-bit relative; the longest shipped one is 24162 of 32767 (`tests/test_scr.py` measures
  targets). English that doubles a long branch needs a trampoline or shorter text: check at insertion.
- Executable: no code cave identified yet. Needed only if phase 5 adds code (VWF); find it then and trap-fill it.
