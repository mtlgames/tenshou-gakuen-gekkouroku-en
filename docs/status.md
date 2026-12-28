# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9. Release: passed. All phases done; v1.0 published 2026-12-28 (GitHub release, repo public: D14).
- **Phase 9:** `tools/release.py --version 1.0 --force` -> `release/`: xdelta (236 MB) and zip with
  `docs/zip/README.md`, re-applied to the clean disc and audited. Playtests of all 18 chapters: `docs/bugs.md`.
  - xdelta3 needs `-B` at most 2 GiB on this disc (`release.py`, `tools/patchaudit.py`): above it nothing matches.
- The patch carries 227 MB of re-encoded movie pictures, i.e. the game's footage under the English text
  (`docs/decisions.md` D13).
- **Phase 8 passed (2026-12-28):** codex passed all 493 contact sheets (menus, stress saves, lines, choices, every redrawn
  picture, every movie); check: `qa_gate.py check` (command in `docs/status.json`).
  - Every line was drawn by the game once (`tools/debug/walk.py`, then `textcover.py`): 19811 of 19817; the other 6 with
    their reason in `docs/text_unshown.tsv`. Lines are shown one by one, not in their scene, and only one in twelve has a
    picture; the rest is proved by the game's log and the width gate. Playtests are the first real play in English.
  - After a change to `script/`: build, `audit.py`, walk (only changed scripts run again), `tour.py sheets`, `qa_gate.py init`,
    `todo`, `vqa.py codex` on the chunks. After one to `gfx/`: `tour.py pics` instead of the walk (~8 min).
  - What the reviewer is told to accept, with the reason: `docs/visual-qa-brief.md` ("debag001" of the original in s1508, seven
    W's over a name plate, pages that end mid-sentence as the original's do).
  - Never seen on screen, only their boxes with other text: "Can't be viewed yet" (0xE26A0), "Trigger Condition" (0xDF8E8), "End
    training and return to the surface?" (0xDA958), "Victory Condition" (0xDF990). Let a playtester look for them.
- **Phase 7 passed (2026-12-27):** `tools/gate.py` exits 0 on `build/gekkouroku_en.iso`: tests, phase 6's check, widths, a
  build that reads itself back, every changed byte accounted for, no Japanese in 1095 files, boots. It runs independent
  steps together (about 5 min); don't edit `tools/`, `script/` or `gfx/` while it runs.
  - The harness runs checks with an invalid stdin: a `subprocess.run` that captures output needs `stdin=subprocess.DEVNULL`
    or it dies with WinError 6 (fixed in `gate.py`, `check.py`, `exe.py`; the gate exits 0 that way too).
  - A new hook in `asm/text.asm` needs its address in `tools/patch_ranges.txt`, or the audit fails (six of the name entry's
    were missing). Only booting was checked here: no redrawn picture or movie of this session was seen in the emulator.
- **Phase 6 passed (2026-12-27), again after the review of 4e79415:** every line is English and in a batch review, no
  finding is open, all 21 chapters pass the story review, 287 pictures and 85 movies are redrawn (113 pictures kept).
  Check: `tools/batches.py check`. It also fails on a line no batch review covers, an open finding and a report whose
  findings can't be read.
  - Findings that were declined or need a word, with the reason: `docs/findings.tsv`. A line with two or more Critical or
    Important findings needs its row there even when it changed. Every Minor of the batch and story reviews by id:
    `docs/polish.md`, rewritten by `tools/findings.py polish` ("reworded" = the line changed after the finding, not that
    anyone compared the two). One ID typo in `work/tl/review/b040+b041.md` was corrected in the report itself.
  - Names of the first game keep its spelling, short ones too (D12); `glossary.md`, "Names shared with the first game".
  - All 15 summon movies were looked at as encoded (title coming in, standing, fading): no Japanese left.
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
- **Disk cleaned after v1.0** (the skill's `clean.py`): refetch the emulators and tools (`AGENTS.md`, Paths), then
  `tools/arc.py x work/movie . movie`, `tools/movies.py make` and `tools/build.py` before new work.
- **Next:** player bug reports (GitHub issues). What no playtester reached: `docs/bugs.md`.
- **Tools:** `tools/arc.py` (extract to `work/arc`), `tools/scr.py` (parse scripts), `tools/extract.py` (text),
  `tools/tim2.py` (graphics sheets), `tools/batches.py` (translation), `tools/review.py` (codex), `tools/gfx.py` and
  `tools/movies.py` (redraws from the recipes in `gfx/`), `tools/audit.py`, `tools/leftover.py`.
- **Facts for later phases:**
  - Script jumps are s16: `extract.rebuild` stops with an error when English pushes one too far (the marker build caps
    its filler at 14000 bytes a script for that).
  - A map place forced into the prize line runs off the box in its shot; no real line does that.
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user** (nothing holds work up): defaults to confirm or change: font PT Serif Bold and three lines of
  dialogue (D10); hero's default name Yakumo Kusanagi, nickname Yakumon (D11);
  names shared with the first game keep its short forms, such as "Maple Bell (M)" and "MVP" (D12).
