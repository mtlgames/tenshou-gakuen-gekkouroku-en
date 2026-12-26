# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate: not started.
- **Phase 5 passed (2026-12-27):** proportional English font (D10) and engine patch `asm/text.asm`; `tools/build.py`
  puts English in; `tools/marker.py` builds the marker disc. All 51 text groups have a box and a shot
  (`docs/boxes.tsv`; `bash tools/debug/boxes.sh` remakes the shots); check: `tools/width_gate.py --marker`.
- **Phase 4 passed (2026-12-26):** `tools/extract.py` writes 44286 strings to `script/`;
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
- **Next:** phase 6: glossary (start from the prequel's), translator and reviewer briefs, `tools/batches.py`, a pilot
  batch, then the script. Budgets for the brief: `tools/boxes_px.py` (dialogue 3 lines of 450 px, 191 bytes a page).
  `[c:61..]` is what a character calls the hero (`docs/re/text.md`).
- **Tools:** `tools/arc.py` (extract to `work/arc`), `tools/scr.py` (parse scripts), `tools/extract.py` (text),
  `tools/tim2.py` (graphics sheets).
- **Facts for later phases:**
  - Script jumps are s16: `extract.rebuild` stops with an error when English pushes one too far (the marker build caps
    its filler at 14000 bytes a script for that).
  - Still Japanese on screen and drawn as graphics: menus, headers, name-entry labels, stat letters (`docs/re/graphics.md`).
  - Not seen in the marker build: "can't view yet" (0xE26A0), linked-skill conditions (0xDF8E8), retire from a dungeon
    (0xDA958), 0xDF990. Same boxes as strings that were seen; look at them in phase 8.
  - A map place forced into the prize line runs off the box in its shot; no real line does that.
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user** (nothing holds work up): defaults to confirm or change: font PT Serif Bold and three lines of
  dialogue (D10); hero's default name Yakumo Kusanagi, nickname Yakumon (D11).
