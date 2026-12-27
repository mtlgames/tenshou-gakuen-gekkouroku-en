# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check: not started. Its check, `tools/gate.py`, is written but has not been run to the end.
- **Phase 6 passed (2026-12-27), again after the review of d39eeea:** every line is English and in a batch review, no
  finding is open, all 21 chapters pass the story review, 285 pictures and 85 movies are redrawn (115 pictures kept).
  Check: `tools/batches.py check`. It now also fails on a line no batch review covers and on an open finding.
  - Findings that were declined, with the reason: `docs/findings.tsv`. Every Minor by id: `docs/polish.md`, rewritten by
    `tools/findings.py polish` ("reworded" = the line changed after the finding, not that anyone compared the two).
  - A `{CALL}`-style marker left in a line now fails lint and the build (it printed as typed in six messages).
  - Seen on the built disc: the six `{CALL}` messages as compiled, and the three Mizuchi names in the battle's name box
    (`tools/debug/names.lua`, which puts any enemy's name on the tutorial battle's enemy; not met in their own battle).
  - `tools/movies.py make` had put the Japanese staff roll back and marked it up to date; it now runs a movie's own script
    (`tools/gfx_staffroll.py`) and stops when a recipe changes no frame. Don't edit `tools/` while it runs.
  - After any change to a line run `tools/review.py story`: the check wants a verdict on the chapter as it is now.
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
- **Next:** phase 7: run `tools/gate.py` and settle what it reports. Then phase 8: every line shown once by `tools/debug/walk.py` (new, untested), menus by `tools/debug/boxes.sh ISO OUT`,
  the same tour on the original disc, verdicts by codex (`vqa.py`); then phase 9: `tools/release.py`,
  README's placeholders, playtests.
- **Tools:** `tools/arc.py` (extract to `work/arc`), `tools/scr.py` (parse scripts), `tools/extract.py` (text),
  `tools/tim2.py` (graphics sheets), `tools/batches.py` (translation), `tools/review.py` (codex), `tools/gfx.py` and
  `tools/movies.py` (redraws from the recipes in `gfx/`), `tools/audit.py`, `tools/leftover.py`.
- **Facts for later phases:**
  - Script jumps are s16: `extract.rebuild` stops with an error when English pushes one too far (the marker build caps
    its filler at 14000 bytes a script for that).
  - Not seen in the marker build: "can't view yet" (0xE26A0), linked-skill conditions (0xDF8E8), retire from a dungeon
    (0xDA958), 0xDF990. Same boxes as strings that were seen; look at them in phase 8.
  - A map place forced into the prize line runs off the box in its shot; no real line does that.
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user** (nothing holds work up): defaults to confirm or change: font PT Serif Bold and three lines of
  dialogue (D10); hero's default name Yakumo Kusanagi, nickname Yakumon (D11).
