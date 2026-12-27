"""The game's executable: the engine patch (asm/text.asm) and longer strings (docs/re/text.md, "Executable").

    python -X utf8 tools/exe.py     # list the strings that can't move, and why

New code and moved strings are a second segment at 0x1EE0000. Code that takes a string's address ends in
`addiu reg, reg, low half`; that instruction becomes `lw reg, slot(gp)`, and the slot, in the room of a string that is
unused or has itself moved, holds the new address. Pointers in data are simply changed."""
import re
import struct
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

import extract
import font

ROOT = Path(__file__).resolve().parents[1]
ARMIPS = ROOT / "tools/armips/armips.exe"
NAME = "slpm_669.06"
BASE = extract.EXE_BASE
TEXT = (0x100000, 0x1C9000)
GP = 0x1ED0F0
SEG, SEG_FILE_END = 0x1EE0000, 0x1EF9AC0  # up to cells_room of asm/text.asm
NOT_TEXT = {0x191260, 0x1005F4, 0x1005F8, 0x189C60}  # read by hand: their registers hold other things by then
SPARE = 0xE7290, 0xE7448  # days of the month for a birthday nobody asks for: no code uses them; room for slots
CALLER_SAVED = (1, 2, 3, *range(4, 16), 24, 25)


def signed(v):
    return (v & 0xFFFF ^ 0x8000) - 0x8000


def written(x):
    """The register an instruction writes, or None."""
    op = x >> 26
    if op in (0, 0x1C):
        return x >> 11 & 31
    if 8 <= op <= 0xF or op in (0x18, 0x19, 0x1A, 0x1B, 0x1E, 0x37) or 0x20 <= op <= 0x27:
        return x >> 16 & 31
    if op in (0x10, 0x11, 0x12) and x >> 21 & 31 in (0, 1, 2):
        return x >> 16 & 31
    return None


def references(data):
    """{address: [(place, opcode)]}: every instruction that adds a low half to a register set by lui, following the
    branches. An address reached by only some of the paths to the instruction counts too."""
    first, last = TEXT
    words = struct.unpack_from(f"<{(last - first) // 4}I", data, first - BASE)
    entries = {first} | {(w & 0x3FFFFFF) << 2 for w in words if w >> 26 == 3}
    entries |= set(struct.unpack_from(f"<{len(data) // 4 - 0x400}I", data, 0x1000))
    entries = sorted(e for e in entries if first <= e < last and e % 4 == 0)
    found, states, work = defaultdict(set), {}, [(e, {}) for e in entries]
    indirect = []

    def step(at, state):
        x = words[(at - first) // 4]
        op, rs, rt = x >> 26, x >> 21 & 31, x >> 16 & 31
        if op == 0xF:
            state[rt] = frozenset([(x & 0xFFFF) << 16])
            return state
        if op in (9, 0x19) or 0x1A <= op <= 0x1F or 0x20 <= op <= 0x3F:
            for high in state.get(rs, ()):
                found[(high + signed(x)) & 0xFFFFFFFF].add((at, op))
        target = written(x)
        if target is not None:
            state.pop(target, None)
        if op in (0, 0x1C) and x & 0x7FF in (0x2D, 0x21, 0x25) and rt == 0 and rs in state:  # move
            state[target] = state[rs]
        return state

    def visit(at, state):
        old = states.get(at)
        if old is not None:
            merged = {r: old.get(r, frozenset()) | state.get(r, frozenset()) for r in old.keys() | state.keys()}
            if merged == old:
                return
            state = merged
        states[at] = dict(state)
        state = dict(state)
        while first <= at < last - 4:
            x = words[(at - first) // 4]
            op, fn = x >> 26, x & 63
            branch = op in (4, 5, 6, 7, 0x14, 0x15, 0x16, 0x17) or op == 1 and (x >> 16 & 31) & 0xC == 0 or (
                op == 0x11 and x >> 21 & 31 == 8) or (op in (0x10, 0x12) and x >> 21 & 31 == 8)
            if branch or op in (2, 3) or op == 0 and fn in (8, 9):
                likely = op >= 0x14 and op <= 0x17 or op == 1 and x >> 17 & 1 or (
                    op in (0x10, 0x11, 0x12) and x >> 17 & 1)
                after = step(at + 4, dict(state))
                if branch:
                    work.append((at + 4 + signed(x) * 4, after))
                    if op == 4 and x >> 16 & 0x3FF == 0:
                        return
                    state = state if likely else after
                elif op == 2:
                    work.append(((x & 0x3FFFFFF) << 2, after))
                    return
                elif op == 0 and fn == 8:
                    if x >> 21 & 31 != 31:
                        indirect.append((at, after))
                    return
                else:  # a call
                    state = {r: v for r, v in after.items() if r not in CALLER_SAVED}
                at += 8
            else:
                state = step(at, state)
                at += 4
            if at in states:
                work.append((at, state))
                return

    while work:
        while work:
            at, state = work.pop()
            if first <= at < last:
                visit(at, state)
        # Cases of a switch: blocks nothing else jumps to, in the function of an indirect jump.
        for at, state in indirect:
            end = next((e for e in entries if e > at), last)
            place = at + 8
            while place < end:
                x = words[(place - 8 - first) // 4]
                ends = x >> 26 == 2 or x >> 16 == 0x1000 or x >> 26 == 0 and x & 63 == 8
                if ends and place not in states and words[(place - first) // 4]:
                    work.append((place, state))
                place += 4
        indirect.clear()
    return {a: sorted(s) for a, s in found.items()}


def plan(data):
    """[(span, [addiu places], [pointer places], reason it can't move or "")] for every string."""
    spans = extract.executable(data)[0]
    uses = references(data)
    pointers = defaultdict(list)
    for i, w in enumerate(struct.unpack_from(f"<{(len(data) - (TEXT[1] - BASE)) // 4}I", data, TEXT[1] - BASE)):
        pointers[w].append(TEXT[1] - BASE + 4 * i)
    out = []
    for s in spans:
        start, code, why = s.start + BASE, [], ""
        for a in range(start, s.end + BASE):
            for place, op in uses.get(a, ()):
                if place in NOT_TEXT:
                    continue
                if a == start and op in (9, 0x19):
                    code.append(place)
                else:
                    why = f"copied or read in place at {place:#x}"
            if a > start and pointers.get(a):
                why = why or f"pointer into it at {pointers[a][0] + BASE:#x}"
        if not code and not pointers.get(start):
            why = why or "nothing points at it"
        out.append((s, code, pointers.get(start, []), why))
    return out


def room(data, s):
    """Bytes a string may use where it is, without its NUL: strings start at multiples of 8 (4 in tables)."""
    for align in (8, 4):
        n = (s.end - s.start + align) // align * align - 1
        if s.start % align == 0 and not any(data[s.end : s.start + n + 1]):
            return n
    return s.end - s.start


def assemble(data, work):
    """(patched executable, new segment) without any moved string. work: folder for the temporary files."""
    work.mkdir(parents=True, exist_ok=True)
    source, out, segment, widths = (work / n for n in ("exe.in", "exe.out", "segment.bin", "widths.bin"))
    source.write_bytes(data)
    widths.write_bytes(bytes(font.widths()))
    names = [a for k, p in (("IN", source), ("OUT", out), ("SEGMENT", segment), ("WIDTH_FILE", widths))
             for a in ("-strequ", k, p.resolve().as_posix())]
    run = subprocess.run([ARMIPS, "asm/text.asm", *names], capture_output=True, text=True, cwd=ROOT,
                         stdin=subprocess.DEVNULL)  # stdin: as in gate.py
    if run.returncode or "warning" in run.stdout:
        raise SystemExit(run.stdout + run.stderr)
    assert out.stat().st_size == len(data), "the patch changed the size of the executable"
    return bytearray(out.read_bytes()), bytearray(segment.read_bytes())


def build(data, texts, work):
    """The English executable. texts: {string id: English}."""
    out, segment = assemble(data, work)
    moved, slots = [], [at for at in range(*SPARE, 4)]
    for s, code, pointers, why in plan(data):
        text = texts.get(f"{s.start:06x}")
        if not text:
            continue
        raw, most = extract.encode(text), room(data, s)
        if len(raw) <= most:
            out[s.start : s.start + most + 1] = raw.ljust(most + 1, b"\0")
            continue
        if why:
            raise ValueError(f"{s.start:06x}: {len(raw)} bytes in a {most}-byte string that can't move: {why}")
        moved.append((raw, code, pointers))
        out[s.start : s.start + most + 1] = bytes(most + 1)
        slots += [a for a in range((s.start + 3) // 4 * 4, s.start + most - 2, 4) if abs(a + BASE - GP) < 0x8000]
    for raw, code, pointers in moved:
        address = SEG + len(segment)
        segment += raw + bytes(8 - len(raw) % 8)
        for at in pointers:
            struct.pack_into("<I", out, at, address)
        if code:
            slot = slots.pop()
            struct.pack_into("<I", out, slot, address)
            for place in code:
                x = struct.unpack_from("<I", out, place - BASE)[0]
                assert x >> 26 in (9, 0x19), f"{place:#x} was patched"
                load = 0x23 << 26 | 28 << 21 | x & 0x1F0000 | (slot + BASE - GP) & 0xFFFF
                struct.pack_into("<I", out, place - BASE, load)
    assert len(segment) <= SEG_FILE_END - SEG, "the new segment is full"
    return bytes(add_segment(out, segment))


def add_segment(out, segment):
    """The new segment goes at the end of the file; its program header into the unused space after the first."""
    offset, size, count = struct.unpack_from("<I", out, 0x1C)[0], *struct.unpack_from("<2H", out, 0x2A)
    assert (size, count) == (0x20, 1) and not any(out[offset + size : offset + 2 * size])
    out += bytes(-len(out) % 0x1000)
    struct.pack_into("<8I", out, offset + size, 1, len(out), SEG, SEG, len(segment), len(segment), 7, 0x1000)
    struct.pack_into("<H", out, 0x2C, 2)
    return out + segment


if __name__ == "__main__":
    for s, code, pointers, why in plan(extract.executable_bytes()):
        if why:
            print(f"{s.start:06x} {why}: {s.jp[:50]}")
