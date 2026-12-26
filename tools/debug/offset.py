"""Where a script offset of the original went in a rebuilt script, for the str_<script>_<hex> scenes of warp.lua.

    python -X utf8 tools/debug/offset.py [--marker] s0101_d8a s0102_a50     # -> str_s0101_f02 str_s0102_b10
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import build  # noqa: E402
import extract  # noqa: E402
import marker  # noqa: E402


def main(args):
    wanted = [a.rpartition("_") for a in args if a != "--marker"]
    stems = {f"scenario/{s}" for s, _, _ in wanted}
    texts = marker.texts(sorted(stems)) if "--marker" in args else build.script_texts()
    data = {name.rpartition("/")[2][:-4]: raw for name, raw in extract.files() if name.startswith("scr/dat/")}
    for script, _, offset in wanted:
        at, found = int(offset, 16), texts.get(f"scenario/{script}", {})
        spans = extract.script(data[script])[0]
        assert not any(s.start < at < s.end for s in spans), f"{script} {offset} is inside a string"
        grown = sum(len(extract.stored(s, found[f"{s.start:06x}"])) - (s.end - s.start)
                    for s in spans if s.end <= at and f"{s.start:06x}" in found)
        print(f"str_{script}_{at + grown:x}", end=" ")


if __name__ == "__main__":
    main(sys.argv[1:])
