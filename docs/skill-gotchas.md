# Skill gotchas

One line each: the reference file it belongs in, then the fact. The prequel's list
(`../tenshou-gakuen-gensouroku-en/docs/skill-gotchas.md`) applies here too.

- `assets/release.py`: on a disc over 2 GiB, `-B <image size>` (rounded up to 4 GiB) makes xdelta3 3.1.0 match nothing and the patch holds the disc (1.6 GB after 35 min); cap `-B` at `1 << 31` in `make_patch` and `reapply`.
- `scripts/scene_states.py`: no `--timeout`, so emu.py's 300 s default kills PS2 cold boots when other projects load the machine; `tools/debug/regen.py` wraps `emu_run` to add one.
- `hooks/tsv_cols.py`: flags a scenes.tsv that leaves out the optional third (frames) column on some rows.
- `references/platform-ps2.md`: pcsx2-headless qa-1 intermittently hangs at launch (seen in the prequel's repo): empty `log.txt`, no frame, exit 124. `tools/smoke.py` retries only that case, once.
- `references/pipeline.md` §Checks: a harness may start a check with an invalid stdin handle (Windows): `subprocess.run` with captured output then dies with WinError 6 unless it gets `stdin=subprocess.DEVNULL`.
