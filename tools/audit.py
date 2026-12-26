"""Checks the built files byte by byte against what may change, derived apart from the code that wrote them.

    python -X utf8 tools/audit.py            # after tools/build.py
    python -X utf8 tools/audit.py --ranges   # print what asm/text.asm writes, for tools/patch_ranges.txt

build.verify proves that the disc holds what the build made and nothing else changed; this proves that what it made has no
other change:
- executable: the bytes asm/text.asm writes are the pinned ones (tools/patch_ranges.txt), every other changed byte is in
  a translated string or a reference to a moved one, and each reference reaches the English (tools/romdiff.py);
- scripts, maps and tables: every byte between the strings is the original's, every string is the English, every jump and
  offset moved with it;
- font and pictures: only the Latin glyphs and the redrawn pictures."""
import struct
import sys
from pathlib import Path

import arc
import build
import exe
import extract
import font
import gfx
import iso9660
import romdiff
import tim2

ROOT = Path(__file__).resolve().parents[1]
RANGES = ROOT / "tools/patch_ranges.txt"
BASE = extract.EXE_BASE


# ---- the executable ----
def asm_writes(size, work):
    """Runs (address, length) of everything asm/text.asm writes: where assemblies over unlike files agree."""
    a, b = (exe.assemble(bytes([fill]) * size, work)[0] for fill in (0, 0xFF))
    out = []
    for at in (i for i, (x, y) in enumerate(zip(a, b)) if x == y):
        if out and out[-1][0] + out[-1][1] == at + BASE:
            out[-1][1] += 1
        else:
            out.append([at + BASE, 1])
    return [tuple(r) for r in out]


def pinned():
    lines = RANGES.read_text(encoding="utf-8").splitlines()
    return [tuple(int(v, 16) for v in word.split(":")) for line in lines for word in line.split("#")[0].split()]


def text_at(new, address):
    """The NUL-terminated bytes at an address of the built executable, in either segment."""
    at = address - BASE if address < exe.SEG else address - exe.SEG + struct.unpack_from("<I", new, HEAD2 + 4)[0]
    return new[at:new.index(b"\0", at)]


HEAD2 = 0x54  # the second program header, after the only one of the original


def audit_exe(old, new, texts, work):
    writes = asm_writes(len(old), work)
    if writes != pinned():
        return ["asm/text.asm and tools/patch_ranges.txt differ: " + " ".join(f"{a:X}:{n:X}" for a, n in set(writes) ^ set(pinned()))]
    allowed, errors = [range(a - BASE, a - BASE + n) for a, n in writes], []
    allowed += [range(0x2C, 0x2E), range(HEAD2, HEAD2 + 0x20), range(exe.SPARE[0], exe.SPARE[1])]
    for s, code, pointers, _ in exe.plan(old):
        text = texts.get(f"{s.start:06x}")
        if not text:
            continue
        raw = extract.encode(text)
        allowed.append(range(s.start, s.start + exe.room(old, s) + 1))
        for at in pointers:
            allowed.append(range(at, at + 4))
            if text_at(new, struct.unpack_from("<I", new, at)[0]) != raw:
                errors.append(f"exe {s.start:#x}: the pointer at {at:#x} doesn't reach the English")
        for place in code:
            allowed.append(range(place - BASE, place - BASE + 4))
            x = struct.unpack_from("<I", new, place - BASE)[0]
            if x >> 26 == 0x23:     # lw reg, slot(gp)
                slot = exe.GP + exe.signed(x) - BASE
                if text_at(new, struct.unpack_from("<I", new, slot)[0]) != raw:
                    errors.append(f"exe {s.start:#x}: the slot of {place:#x} doesn't reach the English")
            elif text_at(new, s.start + BASE) != raw or new[place - BASE:place - BASE + 4] != old[place - BASE:place - BASE + 4]:
                errors.append(f"exe {s.start:#x}: {place:#x} doesn't reach the English")
        if not code and not pointers and text_at(new, s.start + BASE) != raw:
            errors.append(f"exe {s.start:#x}: not the English")
    end = -(-len(old) // 0x1000) * 0x1000       # then the new segment
    if any(new[len(old):end]):
        errors.append("exe: bytes between the file and the new segment")
    return errors + [f"exe: {e}" for e in romdiff.check(old, new[:len(old)], allowed, [])[0]]


# ---- files whose strings were replaced ----
def slots(layout, stem, old):
    """[(place, size, base, target)] of the numbers that move with the text: the number is target - base."""
    if layout is extract.script:
        size = struct.unpack_from("<I", old, 4)[0]
        out = [(4, 4, 0, size)]
        for _, _, _, fields in extract.commands(old):
            out += [(at, 2, at + 2, at + 2 + exe.signed(v)) for kind, at, v in fields if kind == "l"]
        return out
    if stem.startswith("prm/"):
        records, size, fields, sized = extract.TABLES[stem[4:]]
        first = records * size + 2 * sized
        bases = [first] + ([first + struct.unpack_from("<H", old, first - 2)[0]] if sized else [])
        out = [(r * size + f, 2, b, b + struct.unpack_from("<H", old, r * size + f)[0])
               for r in range(records) for f, b in zip(fields, bases)]
        return out + ([(first - 2, 2, first, bases[1])] if sized else [])
    return []


def audit_strings(layout, stem, old, new, texts):
    edits = [(s.start, s.end, extract.stored(s, texts[i])) for s in layout(old)[0] if (i := f"{s.start:06x}") in texts]
    moving, errors, pieces, shifts, at, grown = slots(layout, stem, old), [], [], [], 0, 0
    for start, end, raw in edits:
        pieces += [old[at:start], raw]
        grown += len(raw) - (end - start)
        shifts.append((end, grown))
        at = end
    want, got = bytearray(b"".join(pieces) + old[at:]), bytearray(new)

    def moved(x):
        return x + next((g for end, g in reversed(shifts) if end <= x), 0)

    for place, size, base, target in moving:
        here = moved(place)
        value, right = int.from_bytes(new[here:here + size], "little"), (moved(target) - moved(base)) % (1 << 8 * size)
        if value != right:
            errors.append(f"{stem}: {value:#x} at {here:#x}, not {right:#x}")
        want[here:here + size] = got[here:here + size] = bytes(size)
    return errors + ([] if want == got else [f"{stem}: bytes outside the strings changed"])


# ---- font, pictures ----
def audit_font(old, new):
    out = bytearray(new)
    for number, raw in font.glyphs()[0].items():
        at = font.HEADER + number * len(raw)
        out[at:at + len(raw)] = old[at:at + len(raw)]
    return [] if out == old else ["font: bytes outside the Latin glyphs changed"]


def audit_pictures(name, old, new):
    """Outside its picture data (header and tables kept), a file with redrawn pictures is the original."""
    out = bytearray(new)
    for _, _, o in tim2.pictures(old):
        head, end = o + struct.unpack_from("<H", old, o + 12)[0], o + struct.unpack_from("<I", old, o)[0]
        out[head:end] = old[head:end]
    return [] if out == old else [f"{name}: bytes outside the pictures changed"]


def main():
    texts, errors, counts = build.script_texts(), [], {"strings": 0, "pictures": 0}
    known = {name: (layout, stem) for name, layout, stem, _ in extract.sources()}
    with open(arc.ISO, "rb") as a, open(build.OUT, "rb") as b:
        files = {path: (lba, size) for path, lba, size, _ in iso9660.listing(b)}
        perm = arc.permutation(a)
        lba, size = files["/" + exe.NAME.upper()]
        b.seek(lba * 2048)
        errors += audit_exe(extract.executable_bytes(), b.read(size), texts["exe"], build.WORK)
        there = files["/OUT.BIN"][0]
        built = {e[0]: e for e in arc.entries(arc.header(b, there, perm))}
        for name, old in extract.files():
            new = arc.read(b, there, built[name], perm)
            if new == old:
                if name in known and texts.get(known[name][1]):
                    errors.append(f"{name}: has English in script/ but didn't change")
            elif name == font.NAME:
                errors += audit_font(old, new)
            elif name in known:
                counts["strings"] += 1
                errors += audit_strings(*known[name], old, new, texts.get(known[name][1], {}))
            else:
                counts["pictures"] += 1
                errors += audit_pictures(name, old, new)
    print("\n".join(errors[:60]) or f"audit: OK, executable, font, {counts['strings']} files with text, {counts['pictures']} with pictures")
    return bool(errors)


if __name__ == "__main__":
    if sys.argv[1:] == ["--ranges"]:
        print(" ".join(f"{a:X}:{n:X}" for a, n in asm_writes(arc.ELF_SIZE, build.WORK)))
        sys.exit()
    assert len(sys.argv) == 1, __doc__
    sys.exit(main())
