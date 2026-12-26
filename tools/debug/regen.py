"""The debug-tool check: every scene in scenes.tsv from a cold boot, and every stress save loads.

    python -X utf8 tools/debug/regen.py [ISO] [--scenes TSV] [--out DIR] [--jobs N] [--resume]

The default ISO is the original disc; states land in work/states. The base save is written by the game itself
(format a card, new game data, chapter-end save menu, slot 1) on first use, then edited by save.py.
"""
import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

sys.path.append(str(Path(SKILL) / "scripts"))
import scene_states  # noqa: E402

ORIGINAL = "rom/Tenshou Gakuen Gekkouroku (Japan) (Asmik Tokudane Series).iso"
SAVES = ROOT / "work/saves"
FORMAT = "1600 -;8 start;260 -;8 circle;160 -;8 circle;160 -;8 up;40 -;8 circle;900 -"
# 続きから is preselected: skip the movie, start, slot 1, load slot 1, はい, close the message
LOAD = ("1500 -;8 circle;700 -;8 start;300 -;8 circle;600 -;8 circle;300 -;8 circle;150 -;8 up;40 -;8 circle;"
        "600 -;8 circle;1400 -")
MONEY_AT_9999999 = "0x1ec1858=0x7f"

# scene_states has no --timeout, and emu.py's 300 s default kills these runs when other projects load the machine.
_run = scene_states.emu_run
scene_states.emu_run = lambda rom, out, *args: _run(rom, out, *args, "--timeout", "1500")


def tool(*args):
    subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, check=True)


def stress_save(iso):
    base = SAVES / "base.ps2"
    if not base.exists():
        out = ROOT / "work/qa/base_save"
        tool("tools/skill.py", "emu.py", iso, "--out", str(out / "format"), "--route-str", FORMAT, "--timeout", "1500")
        tool("tools/skill.py", "emu.py", iso, "--out", str(out / "save"), "--sav", str(out / "format/memcard1.ps2"),
             "--script", "tools/debug/warp.lua", "--var", "CARD=1", "--var", "SCENE='sc_eye_01'",
             "--var", "AFTER='900 circle 300 circle 300 up circle 900'", "--frames", "8000", "--timeout", "1500")
        SAVES.mkdir(parents=True, exist_ok=True)
        shutil.copy(out / "save/memcard1.ps2", base)
    # widest names and most money; save.py refuses a base whose layout it doesn't recognise
    tool("tools/debug/save.py", str(base), str(SAVES / "stress_max.ps2"), "--money", "9999999",
         "--family", "鬱鬱鬱", "--given", "鬱鬱鬱", "--nick", "鬱鬱鬱鬱鬱")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso", nargs="?", default=ORIGINAL)
    ap.add_argument("--scenes", default="tools/debug/scenes.tsv")
    ap.add_argument("--out", default="work/states")
    ap.add_argument("--jobs", default="4")
    ap.add_argument("--resume", action="store_true", help="skip scenes already proven with this ISO and warp.lua")
    a = ap.parse_args()
    stress_save(a.iso)
    args = ["regen", a.scenes, "--rom", a.iso, "--warp", "tools/debug/warp.lua", "--out", a.out,
            "--jobs", a.jobs, "--frames", "4600", "--sav-cases", "work/saves/stress_*.ps2", "--sav-route", LOAD,
            "--sav-flag", MONEY_AT_9999999, *(["--resume"] if a.resume else [])]
    sys.argv = ["scene_states.py", *args]
    return scene_states.main()


if __name__ == "__main__":
    sys.exit(main())
