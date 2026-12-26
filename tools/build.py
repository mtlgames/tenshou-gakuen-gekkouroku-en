"""Build the disc image: dump the original, repack its archives, rebuild the ISO with mkps2iso.

usage: python -X utf8 tools/build.py      # -> build/gekkouroku_en.iso

With nothing to replace the result is the original byte for byte (tests/test_build.py). No English goes in yet."""
import os
import shutil
import subprocess
from pathlib import Path

import arc
import check_rom

ROOT = Path(__file__).resolve().parents[1]
MKPS2ISO = ROOT / "tools/mkps2iso/mkps2iso-1.1.1-win64"
OUT = ROOT / "build/gekkouroku_en.iso"


def build(work, out, replace=None):
    """replace: {"out"|"voice"|"movie": {entry name: new bytes}}; a named archive is repacked even with no entries.
    work holds about 4 GB of intermediates."""
    check_rom.check()
    files, xml = work / "files", work / "disc.xml"
    shutil.rmtree(files, ignore_errors=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([MKPS2ISO / "dumps2iso.exe", "-q", "-o", files, "-x", xml, arc.ISO], check=True)
    with open(arc.ISO, "rb") as f:
        perm = arc.permutation(f)
    for name, changed in (replace or {}).items():
        archive = files / f"{name}.bin"
        with open(archive, "rb") as src, open(work / "pack.bin", "wb") as dst:
            arc.pack(src, dst, perm, changed)
        os.replace(work / "pack.bin", archive)
    # The listing keeps every file's order, not its sector: a grown archive moves the ones after it.
    subprocess.run([MKPS2ISO / "mkps2iso.exe", "-q", "-y", "-o", out.resolve(), xml], check=True)


if __name__ == "__main__":
    build(ROOT / "build/work", OUT)
    print(f"built {OUT.relative_to(ROOT)}")
