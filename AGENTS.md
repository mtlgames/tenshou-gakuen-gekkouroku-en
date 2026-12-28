# Tenshou Gakuen Gekkouroku (PS2) English translation

Skill: translate-retro-game; `python tools/skill.py` prints its folder. Read its SKILL.md before ROM, text or QA work. `python -X utf8 tools/skill.py <script> ARGS` runs one of its scripts from any shell; never paste a `plugins/cache/<hash>` path.

Sequel to Tenshou Gakuen Gensouroku. Its repo `../tenshou-gakuen-gensouroku-en/` (read-only from here) has the same developer's formats solved: read its `docs/re/`, `tools/`, `asm/` and `glossary.md` before reversing or naming anything, and copy what fits into this repo.

## Commands (run from repo root)
- Build:    `python -X utf8 tools/build.py`  -> build/gekkouroku_en.iso (checks the dump against `rom.sha1` first; puts in the English of `script/`, the font and `asm/text.asm`)
- Extract:  `python -X utf8 tools/extract.py`  -> script/**.json (keeps English; formats and tokens: `docs/re/text.md`)
- Check:    `python -X utf8 tools/check.py`  (every test in `tests/`; the pre-commit hook runs this; fresh clone: `git config core.hooksPath tools/hooks`)
- Widths:   `python -X utf8 tools/width_gate.py`  (every English line fits its box: `tools/boxes_px.py`, `docs/boxes.tsv`; `--marker` also builds and boots build/marker.iso, where every string shows its id)
- Smoke:    `python -X utf8 tools/smoke.py build/gekkouroku_en.iso`  (no argument: the original disc)
- Release:  `python -X utf8 tools/release.py --version 1.0 --force` (gates, patch, verify, zip into `release/`; never publish without the user)
- Debug:    `python -X utf8 tools/debug/regen.py --resume` (every scene from a cold boot; warp and save editor: `docs/re/debug.md`)
- Clean:    `python -X utf8 tools/clean.py` (lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original: `rom/Tenshou Gakuen Gekkouroku (Japan) (Asmik Tokudane Series).iso` (gitignored DVD image; SHA-1 in `rom.sha1`, checked by `tools/check_rom.py`).
- Emulators, this repo's own copies (gitignored; refetch with `tools/skill.py fetch_emu.py <name> --version <tag>`): `tools/pcsx2-headless/` qa-1 (all automated runs), `tools/pcsx2/` v2.8.2 (playing, Qt debugger; make it portable: empty `portable.ini` beside the exe, `tools/emu-config/PCSX2.ini` into `inis/`), BIOS `tools/bios/ps2-0230j-20080220.bin` (`ps2-bios`).
- Tools, same way: `tools/mkps2iso/` v1.1.1, `tools/armips/` v0.11.0, `tools/xdelta3/` v3.1.0.
- Savestates: `work/states/`. Text: `script/`. Tables: `tbl/`. Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: use the plugin's types (`translate-retro-game:translator`, `reviewer`, `visual-qa`, `playtester`, `graphics`), never general-purpose. Independent reviews: the review agent in `docs/decisions.md` D8.
- The user's decisions, with reasons: `docs/decisions.md`. Read it before asking anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Reproduce in the emulator, fix, commit with `Fixes #N`, update `docs/status.md`.
- `emu.py` runs queue for machine-wide slots shared with other repos: run long ones in the background, don't raise `EMU_SLOTS`, never pipe `emu.py` (redirect to a file).

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
