"""Build the disc image: dump the original, repack its archives, rebuild the ISO with mkps2iso.

usage: python -X utf8 tools/build.py      # -> build/gekkouroku_en.iso

build() with nothing to replace gives the original byte for byte (tests/test_build.py). Run as a program it puts in the
English of script/, the English font (tools/font.py), the engine patch (tools/exe.py) and the pictures and movies of gfx/
(tools/gfx.py, tools/movies.py), then reads the disc back."""
import os
import shutil
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import arc
import boxes_px
import check_rom
import exe
import extract
import font
import gfx
import iso9660
import movies
import width_gate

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


def same(a, b, size):
    """Do the next size bytes of two files agree?"""
    while size:
        n = min(size, 1 << 24)
        if a.read(n) != b.read(n):
            return False
        size -= n
    return True


def verify(out, replace, elf):
    """Reads the built disc back: every file and archive entry is the original's, except those in replace and the
    executable, which are exactly what was asked for."""
    with open(arc.ISO, "rb") as a, open(out, "rb") as b:
        old, new = ({path: (lba, size) for path, lba, size, _ in iso9660.listing(f)} for f in (a, b))
        assert old.keys() == new.keys(), f"files differ: {sorted(old.keys() ^ new.keys())}"
        perm = arc.permutation(a)
        for path, (lba, size) in old.items():
            there, there_size = new[path]
            name = path[1:].lower().removesuffix(".bin")
            if replace.get(name):
                was, got = arc.entries(arc.header(a, lba, perm)), arc.entries(arc.header(b, there, perm))
                assert [e[0] for e in was] == [e[0] for e in got], f"{path}: names differ"
                assert replace[name].keys() <= {e[0] for e in was}, f"{path}: {replace[name].keys() - {e[0] for e in was}}"
                for e, f in zip(was, got):
                    want = replace[name].get(e[0])
                    want = arc.read(a, lba, e, perm) if want is None else want
                    assert arc.read(b, there, f, perm) == want, f"{path} {e[0]} is not what was meant"
                continue
            a.seek(lba * 2048)
            b.seek(there * 2048)
            if elf and name == exe.NAME:
                assert b.read(there_size) == elf, f"{path} is not what was meant"
            else:
                assert size == there_size and same(a, b, size), f"{path} is not the original's"
    print("verified: " + ", ".join(f"{len(v)} entries of {k}.bin" for k, v in replace.items()) + f" and {exe.NAME} changed, "
          "nothing else")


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
    for stem, e in boxes_px.entries():
        if e["en"]:
            if width_gate.PLACEHOLDER.search(e["en"]):
                raise ValueError(f"{stem} {e['id']}: placeholder left in {e['en']!r}")
            out.setdefault(stem, {})[e["id"]] = width_gate.fitted(stem, e)
    return out


if __name__ == "__main__":
    changed, elf = english(script_texts(), WORK)
    changed["out"] |= gfx.patches(changed["out"])
    changed["movie"] = movies.made()
    build(WORK, OUT, changed, elf)
    verify(OUT, changed, elf)
    print(f"built {OUT.relative_to(ROOT)}")
