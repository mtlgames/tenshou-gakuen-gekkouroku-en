"""Build the disc image: dump the original, repack its archives, rebuild the ISO with mkps2iso.

usage: python -X utf8 tools/build.py      # -> build/gekkouroku_en.iso

build() with nothing to replace gives the original byte for byte (tests/test_build.py). Run as a program it puts in the
English of script/, the English font (tools/font.py) and the engine patch (tools/exe.py)."""
import json
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import arc
import check_rom
import exe
import extract
import font

ROOT = Path(__file__).resolve().parents[1]
MKPS2ISO = ROOT / "tools/mkps2iso/mkps2iso-1.1.1-win64"
OUT = ROOT / "build/gekkouroku_en.iso"
WORK = ROOT / "build/work"


def build(work, out, replace=None, elf=None):
    """replace: {"out"|"voice"|"movie": {entry name: new bytes}}; a named archive is repacked even with no entries.
    elf: new executable. work holds about 4 GB of intermediates."""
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
    if elf:
        assert (files / exe.NAME).exists()
        (files / exe.NAME).write_bytes(elf)
    # The listing keeps every file's order, not its sector: a grown archive moves the ones after it.
    subprocess.run([MKPS2ISO / "mkps2iso.exe", "-q", "-y", "-o", out.resolve(), xml], check=True)


def rebuilt(name, data, texts):
    return extract.rebuild(extract.classify(name)[0], data, texts)


def english(texts, work):
    """(replace, elf) for build(): the changed files with texts ({script/ stem: {id: text}}), font and engine patch."""
    names, datas, found = [], [], []
    for name, _, stem, data in extract.sources():
        if stem != "exe" and texts.get(stem):
            names.append(name)
            datas.append(data)
            found.append(texts[stem])
    with ProcessPoolExecutor(4) as pool:
        changed = dict(zip(names, pool.map(rebuilt, names, datas, found, chunksize=8)))
    changed[font.NAME] = font.patch(next(d for n, d in extract.files() if n == font.NAME))
    return {"out": changed}, exe.build(extract.executable_bytes(), texts.get("exe", {}), work)


def script_texts():
    """{script/ stem: {id: English}} of everything translated so far."""
    out = {}
    for path in extract.SCRIPT.rglob("*.json"):
        found = {e["id"]: e["en"] for e in json.loads(path.read_text(encoding="utf-8"))["entries"] if e["en"]}
        if found:
            out[path.relative_to(extract.SCRIPT).with_suffix("").as_posix()] = found
    return out


if __name__ == "__main__":
    build(WORK, OUT, *english(script_texts(), WORK))
    print(f"built {OUT.relative_to(ROOT)}")
