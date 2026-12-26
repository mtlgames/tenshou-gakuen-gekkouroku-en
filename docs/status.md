# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool: not started. No build yet.
- **Phase 0, 1 passed (2026-12-26):** tool chain in `tools/`; recon in `docs/re/` (archives and obfuscation, script
  bytecode, encoding, fonts, graphics and movie survey).
- **Next:** phase 2 (warp by script name, string viewer, save editor). Script loader paths: `out/scr/dat/%s`
  (ELF 0x1DACC0, used at 0x13C880 and 0x1358D8); first story script `s0101.dat`. The prequel's
  `tools/debug/` and `docs/re/debug.md` are the model; addresses differ.
- **Tools:** `tools/arc.py` (extract to `work/arc`), `tools/scr.py` (parse scripts), `tools/tim2.py` (graphics sheets).
- **Facts for later phases:**
  - Single-byte ASCII has half-width glyphs already (`docs/re/font.md`; unproven in game).
  - Script jumps are s16: long English branches need checking at insertion (`docs/re/archive.md`).
  - The prequel's repo is still being worked on: read it, don't change it, and check its `glossary.md` again before
    naming anything (empty on 2026-12-26).
  - Smoke takes ~15 s alone, over 2 min when other repos keep the machine at 100% CPU.
- **Open bugs:** none.
- **Waiting on the user:** nothing.
