"""Extract every translatable string to script/ and put it back.

    python -X utf8 tools/extract.py     # script/**.json from the original disc; keeps existing English

A source is one file of the game. layout(data) gives its text spans and a function that fixes the offsets which
cross them; rebuild() swaps the spans for new text. tests/test_extract.py: rebuilding with the extracted Japanese
gives the original bytes, and no Japanese is left outside the spans. Formats: docs/re/text.md.

Tokens in the text: [n] line break, [+] next message command of the same window, [r:N:kana] reading over the next N
characters, [c:hex] a name the game fills in, [x:hex] raw bytes.
"""
import json
import re
import struct
import sys
from pathlib import Path
from typing import NamedTuple

import arc
import font
import scr

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "script"


class Span(NamedTuple):
    start: int
    end: int
    jp: str
    kind: str           # dlg, choice, place, name, caption, title, item, desc, table, menu
    wrap: str = ""      # "" as is, "cmds" message commands, "len16"/"len32" length-prefixed, "csv"/"bare", "fixed"
    speaker: str = ""   # voice code of the line


JAPANESE = re.compile(r"[　-ヿ一-鿿！-～]")
TOKEN = re.compile(r"\[(n|\+|r:\d+:[^\[\]]*|c:(?:[0-9a-f]{2})+|x:(?:[0-9a-f]{2})+)\]")


def chars(raw):
    """cp932 bytes to text; line break is [n], a byte pair that does not encode back the same way is [x:hex]."""
    out, at = [], 0
    while at < len(raw):
        lead = 0x81 <= raw[at] <= 0x9F or 0xE0 <= raw[at] <= 0xFC
        piece = raw[at : at + (2 if lead else 1)]
        try:
            s = piece.decode("cp932")
            same = s.encode("cp932") == piece and s not in ("[", "]", "\r")
        except UnicodeError:
            same = False
        out.append(("[n]" if s == "\n" else s) if same else f"[x:{piece.hex()}]")
        at += len(piece)
    return "".join(out)


def japanese(raw):
    return bool(JAPANESE.search(raw.decode("cp932", "replace").strip()))


def encode(text, commands=False):
    """The bytes of a text. commands: as message commands (01 u16 len, text), with [r:] and [c:] between them."""
    out, run, at = bytearray(), bytearray(), 0

    def flush():
        if commands and run:
            out.extend(b"\x01" + struct.pack("<H", len(run)))
        out.extend(run)
        run.clear()

    def literal(part):
        if "[" in part or "]" in part:
            raise ValueError(f"unknown token in {text!r}")
        for c in part:
            run.extend(font.condensed_code(c) if "\ue020" <= c <= "\ue07e" else c.encode("cp932"))

    for m in TOKEN.finditer(text):
        literal(text[at : m.start()])
        at = m.end()
        name, _, arg = m.group(1).partition(":")
        if name == "n":
            run.extend(b"\n")
        elif name == "x":
            run.extend(bytes.fromhex(arg))
        elif not commands:
            raise ValueError(f"[{name}] outside a message: {text!r}")
        elif name == "+":
            flush()
        else:
            flush()
            if name == "c":
                out.extend(bytes.fromhex(arg))
            else:
                count, _, reading = arg.partition(":")
                raw = reading.encode("cp932")
                out.extend(struct.pack("<BBH", 0x6A, int(count), len(raw)) + raw)
    literal(text[at:])
    flush()
    return bytes(out)


# ---- scripts (scr/dat, btl/scr) ----

MESSAGE, RUBY, NAMES = 0x01, 0x6A, {0x60, 0x61}
STRING_KINDS = {0x1100: "choice", 0x1101: "choice", 0x1103: "choice", 0x1104: "choice", 0x3100: "place",
                0x3101: "place", 0x3102: "place", 0x2C04: "name", 0x2C05: "name", 0x78: "caption"}
WAIT, VOICE = 0x15, 0x03
SIZE = {"1": 1, "m": 1, "i": 2, "w": 2, "t": 2, "l": 2, "4": 4}


def commands(data):
    """[(start, end, op, [(kind, offset, value)])]"""
    out = []
    for start, op, args in scr.parse(data):
        at, fields = start + (op.bit_length() + 7) // 8, []
        for kind, value in zip(scr.FORMATS[op], args):
            fields.append((kind, at, value))
            at += 2 + len(value) if kind == "s" else SIZE[kind]
        out.append((start, at, op, fields))
    return out


def script(data):
    cmds = commands(data)
    size = struct.unpack_from("<I", data, 4)[0]
    jumps = [(at, at + 2 + v - (0x10000 if v >= 0x8000 else 0)) for c in cmds for k, at, v in c[3] if k == "l"]
    starts = [c[0] for c in cmds]
    targets, i = set(), 0
    for target in sorted(t for _, t in jumps):  # a target may point at the zero padding before its command
        while i < len(starts) and starts[i] < target:
            i += 1
        targets.add(starts[i] if i < len(starts) else size)
    spans, unit, speaker, speakers = [], [], "", {}

    def close():
        draws = [k for k, c in enumerate(unit) if c[2] in NAMES or c[2] == MESSAGE and c[3][0][2].strip()]
        if draws and any(c[2] == MESSAGE and japanese(c[3][0][2]) for c in unit):
            first, last = draws[0], draws[-1]
            while first and unit[first - 1][2] == RUBY:  # a reading comes before its kanji
                first -= 1
            text, previous = [], None
            for start, end, op, fields in unit[first : last + 1]:
                if op == MESSAGE:
                    text.append(("[+]" if previous == MESSAGE else "") + chars(fields[0][2]))
                elif op == RUBY:
                    text.append(f"[r:{fields[0][2]}:{chars(fields[1][2])}]")
                else:
                    text.append(f"[c:{data[start:end].hex()}]")
                previous = op
            spans.append(Span(unit[first][0], unit[last][1], "".join(text), "dlg", "cmds", speakers[unit[first][0]]))
        unit.clear()

    for command in cmds:
        start, _, op, fields = command
        if start in targets:
            close()
        if op == VOICE:
            found = re.search(rb"\d{4}([a-z]{2}\w)$", fields[0][2])  # 0805m0160bog, 0805m0020yu2
            speaker = found[1].decode() if found else ""
        elif op == WAIT:
            speaker = ""
        if op == MESSAGE or op == RUBY or op in NAMES:
            speakers[start] = speaker
            unit.append(command)
            continue
        close()
        if op in STRING_KINDS:
            for kind, at, value in fields:
                if kind == "s" and japanese(value):
                    spans.append(Span(at, at + 2 + len(value), chars(value), STRING_KINDS[op], "len16"))
    close()

    def fix(out, moved):
        struct.pack_into("<I", out, 4, moved(size))
        for at, target in jumps:
            delta = moved(target) - moved(at + 2)
            if not -0x8000 <= delta < 0x8000:
                raise ValueError(f"jump at {at:#x} no longer fits s16 ({delta})")
            struct.pack_into("<h", out, moved(at), delta)

    return sorted(spans), fix


# ---- battle maps (btl/map): u32 length (with NUL), string ----


def battle_map(data):
    spans, at = [], 8
    while at < len(data) - 4:
        n = struct.unpack_from("<I", data, at)[0]
        raw = data[at + 4 : at + 3 + n]
        if 2 < n <= 256 and at + 4 + n <= len(data) and data[at + 3 + n] == 0 and 0 not in raw and japanese(raw):
            # name of the battle, how to win, how to lose
            spans.append(Span(at, at + 4 + n, chars(raw), "goal" if spans else "title", "len32"))
            at += 4 + n
        else:
            at += 1
    return spans, lambda out, moved: None


# ---- parameter tables (btl/prm): records with u16 offsets into NUL-terminated string pools after them ----

# name: (records, record size, offset of each pool's field in a record, u16 first-pool size before the pools?)
TABLES = {"sysitm": (300, 30, (0, 2), True), "sysskl": (1000, 24, (0, 2), True), "syschr": (100, 88, (0,), False)}


def table(data, records, size, fields, sized):
    names = records * size + (2 if sized else 0)
    bases = [names]
    if sized:
        bases.append(names + struct.unpack_from("<H", data, names - 2)[0])
    spans, at = [], names
    while at < len(data):
        end = data.index(b"\0", at)
        if japanese(data[at:end]):
            kind = "desc" if sized and at >= bases[1] else "item"
            spans.append(Span(at, end, chars(data[at:end]), kind))
        at = end + 1

    def fix(out, moved):
        def offset(where, value):
            struct.pack_into("<H", out, moved(where), value)  # struct.error past 65535: the pool is too long

        for record in range(records):
            for field, base in zip(fields, bases):
                where = record * size + field
                offset(where, moved(base + struct.unpack_from("<H", data, where)[0]) - moved(base))
        if sized:
            offset(names - 2, moved(bases[1]) - moved(names))

    return spans, fix


# ---- extras menu tables: CRLF CSV, quoted fields may hold a bare LF; row 0 is the column names ----

CSV_FIELD = re.compile(rb'("(?:[^"]|"")*"|[^,\r\n]*)(,|\r\n|\n|$)')


def csv(data, keys=(), header=1, kinds=None):
    """keys: columns the game looks up rather than draws; header: rows of column names; kinds: {column: kind}."""
    spans, row, column = [], 0, 0
    for m in CSV_FIELD.finditer(data):
        start, end = m.span(1)
        quoted = m[1].startswith(b'"')
        if quoted:
            start, end = start + 1, end - 1
        if row >= header and column not in keys and japanese(data[start:end]):
            kind = (kinds or {}).get(column, "table")
            spans.append(Span(start, end, chars(data[start:end]), kind, "csv" if quoted else "bare"))
        row, column = (row, column + 1) if m[2] == b"," else (row + 1, 0)
    return spans, lambda out, moved: None


# ---- executable ----

EXE_BASE = 0xFF000  # address = file offset + this
# Menus, system and save messages. Below 0xD6000 is the name-entry character grid (engine work, docs/re/text.md).
EXE_TEXT = (0xD6000, 0xE7E50)
EXE_DRAWN = {0xDF990, 0xDF9A0, 0xE66F0, 0xE7778, 0xE79A8, 0xE79B8}  # look like the printf lines, but are on screen
NUL_TEXT = re.compile(rb"(?:[\x81-\x9f\xe0-\xfc][\x40-\x7e\x80-\xfc]|[\x20-\x7e\x0a\x0d])+(?=\x00)")
KANA = re.compile(r"[぀-ヿ]")


def executable(data):
    words = struct.unpack(f"<{len(data) // 4}I", data[: len(data) // 4 * 4])
    pointed = {w - EXE_BASE for w in words if EXE_BASE <= w < EXE_BASE + len(data)}
    spans = []
    for m in NUL_TEXT.finditer(data, *EXE_TEXT):
        start, end = m.span()
        if data[start - 1]:  # glued to binary data: the first bytes may be the tail of a number that reads as text
            named = next((at for at in range(start, end) if at in pointed), None)
            if named is None:
                while start < end and data[start] < 0x80:
                    start += 1
                if not KANA.search(data[start:end].decode("cp932", "replace")):
                    continue
            else:
                start = named
        try:
            text = data[start:end].decode("cp932")
        except UnicodeError:
            continue
        if not JAPANESE.search(text.strip()) or re.search("[-]", text):
            continue
        # a printf line of the developers; a lone character nothing points at is data that happens to decode
        if start not in pointed and start not in EXE_DRAWN and (text.endswith("\n") or sum(ord(c) > 0x7F for c in text) < 2):
            continue
        spans.append(Span(start, end, chars(data[start:end]), "menu", "fixed"))
    return spans, lambda out, moved: None


# ---- rebuild and dump ----


def stored(span, text):
    """The bytes that replace data[span.start:span.end] for this text."""
    raw = encode(text, span.wrap == "cmds")
    if span.wrap == "len16":
        return struct.pack("<H", len(raw)) + raw
    if span.wrap == "len32":
        return struct.pack("<I", len(raw) + 1) + raw + b"\0"
    if span.wrap in ("csv", "bare"):
        if b'"' in raw:
            raise ValueError(f'{span.start:06x}: " in a table field: {text!r}')
        return b'"' + raw + b'"' if span.wrap == "bare" and re.search(rb"[,\r\n]", raw) else raw
    if span.wrap == "fixed":
        room = span.end - span.start
        if len(raw) > room:  # shortcut: in place only; insertion (phase 7) must move longer strings and repoint
            raise ValueError(f"{span.start:06x}: {len(raw)} bytes in a {room}-byte string")
        return raw + bytes(room - len(raw))
    return raw


def rebuild(layout, data, texts):
    """data with each span named in texts ({id: text}) replaced, and every offset across a change updated."""
    spans, fix = layout(data)
    unknown = set(texts) - {f"{s.start:06x}" for s in spans}
    if unknown:
        raise ValueError(f"no such string: {sorted(unknown)[:5]}")
    edits = [(s.start, s.end, stored(s, texts[f"{s.start:06x}"])) for s in spans if f"{s.start:06x}" in texts]
    out, at = bytearray(), 0
    for start, end, new in edits:
        assert start >= at, f"overlap at {start:#x}"
        out += data[at:start] + new
        at = end
    out += data[at:]

    def moved(x):
        assert not any(a < x < b for a, b, _ in edits), f"an offset points inside a string at {x:#x}"
        return x + sum(len(new) - (b - a) for a, b, new in edits if b <= x)

    fix(out, moved)
    return bytes(out)


# Developer leftovers in older command layouts, which no parser handles (docs/re/text.md).
SKIP = re.compile(r"(adv_test|clear_test|iroiro_test|person|run_test|script_t\w+)\.dat|init\.btl")


def classify(name):
    """(layout, script/ path without .json) of an OUT.BIN entry, or None."""
    folder, _, file = name.rpartition("/")
    stem, _, ext = file.rpartition(".")
    if SKIP.fullmatch(file):
        return None
    if folder == "scr/dat":
        return script, f"scenario/{stem}"
    if folder == "btl/scr":
        return script, f"battle/{stem}"
    if folder == "btl/map" and ext == "btl":
        return battle_map, f"map/{stem}"
    if folder == "btl/prm" and stem in TABLES:
        return (lambda data: table(data, *TABLES[stem])), f"prm/{stem}"
    if name == "scr/img/embed.bin":
        return (lambda data: csv(data, keys=(0,))), "omake/embed"
    if name == "scr/opt/option.bin":  # the names of the options are drawn from a picture
        return (lambda data: csv(data, keys=(0,), header=0)), "omake/option"
    if name == "scr/mini/gg/gg.bin":
        return (lambda data: csv(data, kinds={1: "name"})), "omake/gg"
    if folder == "scr/gekkou" and stem.startswith("person"):
        return (lambda data: csv(data, kinds={2: "name", 3: "profile"})), f"omake/{stem}"
    if folder == "scr/gekkou" and stem.startswith("term"):
        return (lambda data: csv(data, kinds={2: "name"})), f"omake/{stem}"
    if folder == "scr/gekkou" and ext == "bin":
        return csv, f"omake/{stem}"
    return None


def files():
    """(entry name, bytes) of every OUT.BIN file."""
    lba = arc.ARCHIVES["out"]
    with open(arc.ISO, "rb") as f:
        perm = arc.permutation(f)
        for entry in arc.entries(arc.header(f, lba, perm)):
            yield entry[0], arc.read(f, lba, entry, perm)


def executable_bytes():
    with open(arc.ISO, "rb") as f:
        f.seek(arc.ELF_LBA * 2048)
        return f.read(arc.ELF_SIZE)


def sources():
    """(file, layout, script/ stem, bytes)"""
    for name, data in files():
        found = classify(name)
        if found:
            yield name, *found, data
    yield "SLPM_669.06", executable, "exe", executable_bytes()


def entry(span):
    out = {"id": f"{span.start:06x}", "kind": span.kind}
    if span.speaker:
        out["speaker"] = span.speaker
    out.update(jp=span.jp, en="")
    return out


def dump():
    total = written = 0
    for name, layout, stem, data in sources():
        entries = [entry(s) for s in layout(data)[0]]
        if not entries:
            continue
        path = SCRIPT / f"{stem}.json"
        if path.exists():
            old = {(e["id"], e["jp"]): e["en"] for e in json.loads(path.read_text(encoding="utf-8"))["entries"]}
            for e in entries:
                e["en"] = old.pop((e["id"], e["jp"]), "")
            lost = [key for key, en in old.items() if en]
            assert not lost, f"{path}: dump would drop the English of {lost[:5]}"
        path.parent.mkdir(parents=True, exist_ok=True)
        doc = {"file": name, "entries": entries}
        path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        written += 1
        total += len(entries)
    print(f"{total} strings in {written} files under {SCRIPT.name}/")


if __name__ == "__main__":
    assert len(sys.argv) == 1, __doc__
    dump()
