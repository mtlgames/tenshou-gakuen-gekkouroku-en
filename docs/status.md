# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build: not started.
- **Phase 4 passed (2026-12-26):** `tools/extract.py` writes 44287 strings (22019 unique) to `script/`;
  `rebuild()` puts text back and fixes jumps and offsets; roundtrip and coverage in `tests/test_extract.py`
  (formats, tokens, what is left out: `docs/re/text.md`).
- **Phase 3 passed (2026-12-26):** `tools/build.py` dumps the disc, repacks archives (`arc.pack`) and rebuilds with
  mkps2iso; with no edits it is byte-identical (`tests/test_build.py`, ~50 s, part of `check.py`). A grown archive
  boots (`docs/re/archive.md`).
- **Phase 2 passed (2026-12-26):** `tools/debug/regen.py` (38 checks: 37 scenes and a stress save), warp and string
  viewer `tools/debug/warp.lua`, save editor `tools/debug/save.py`: `docs/re/debug.md`. A full run takes about an
  hour on a loaded machine; `--resume` reuses proven states.
- **Phase 0, 1 passed (2026-12-26):** tool chain in `tools/`; recon in `docs/re/` (archives and obfuscation, script
  bytecode, encoding, fonts, graphics and movie survey).
- **Next:** phase 5: font/VWF decision, marker build through `extract.rebuild` + `arc.pack`, width gate per text
  group. Prove in game what phase 4 only assumed: grown battle-map titles, `btl/prm` pools and CSV fields; which
  name `[c:60..]`/`[c:61..]` print. Executable strings need relocation; name entry needs an English grid.
- **Tools:** `tools/arc.py` (extract to `work/arc`), `tools/scr.py` (parse scripts), `tools/extract.py` (text),
  `tools/tim2.py` (graphics sheets).
- **Facts for later phases:**
  - Single-byte ASCII has half-width glyphs already (`docs/re/font.md`; unproven in game).
  - Script jumps are s16: long English branches need checking at insertion (`docs/re/archive.md`).
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
