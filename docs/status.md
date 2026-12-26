# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon: not started. No build yet.
- **Phase 0 passed (2026-12-26):** repo wired, PCSX2 (headless and GUI), BIOS, mkps2iso, armips and xdelta3 in `tools/`; the original
  disc boots to the title screen, input and Lua work (`emu.py --selfcheck`), the GUI takes keyboard input.
- **Next:** phase 1. The game is the sequel to Tenshou Gakuen Gensouroku by the same developer: start from
  `../tenshou-gakuen-gensouroku-en/docs/re/` and its `tools/` (`arc.py`, `scr.py`, `tim2.py`, `extract.py`) and test each
  format against `OUT.BIN` and `SLPM_669.06` instead of reversing from zero. Disc layout: `docs/re/README.md`.
- **Facts for later phases:**
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
