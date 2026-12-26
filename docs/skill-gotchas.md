# Skill gotchas

One line each: the reference file it belongs in, then the fact. The prequel's list
(`../tenshou-gakuen-gensouroku-en/docs/skill-gotchas.md`) applies here too.

- `references/platform-ps2.md`: pcsx2-headless qa-1 intermittently hangs at launch (seen in the prequel's repo): empty `log.txt`, no frame, exit 124. `tools/smoke.py` retries only that case, once.
