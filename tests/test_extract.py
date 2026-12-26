"""script/ holds every Japanese string of the game, and putting the Japanese back gives the original bytes."""
import json
import re
import struct
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import arc  # noqa: E402
import extract  # noqa: E402
import scr  # noqa: E402

pytestmark = pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")

# Two or more kana in a row, or a run of them: what a Japanese string of this game holds. Kanji-only runs match
# pixel data too often to search for.
KANA_RUN = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]){2,}")
# Files that are pictures, sound banks or animation data: kana byte pairs in them are chance.
BINARY = re.compile(r"\.(tm2|bt2|pck|spk|anm|bnk|frm|gf|ct|ico|bd|hd|sq)$|^btl/(direc|sys)/.*\.bin$")
# Track names of the developers' effect editor, never drawn (docs/re/text.md).
EDITOR = {"待機", "移動", "ボイス", "エフェクト", "ヒットエフェクト", "アニメーション", "テクスチャ", "パーティクル",
          "スプライト", "軌跡", "スクリーン効果", "地面", "円柱", "ＳＥ"}
DEV_FILES = re.compile(r"scr/dat/(adv_test|clear_test|iroiro_test|person|run_test|script_t\w+)\.dat|test\.dat"
                       r"|btl/prm/init\.btl")


@pytest.fixture(scope="module")
def sources():
    return list(extract.sources())


def outside(data, spans, start=0, end=None):
    """Kana runs of data[start:end] that no span covers."""
    return [(hex(m.start()), m[0].decode("cp932", "replace"))
            for m in KANA_RUN.finditer(data, start, len(data) if end is None else end)
            if not any(s.start <= m.start() < s.end for s in spans)]


def test_putting_the_japanese_back_gives_the_original(sources):
    for name, layout, _, data in sources:
        texts = {f"{s.start:06x}": s.jp for s in layout(data)[0]}
        assert extract.rebuild(layout, data, texts) == data, name


def test_script_folder_matches_the_disc(sources):
    wanted = {}
    for name, layout, stem, data in sources:
        spans = layout(data)[0]
        if spans:
            wanted[stem] = [(f"{s.start:06x}", s.jp) for s in spans]
    found = {p.relative_to(extract.SCRIPT).with_suffix("").as_posix():
             [(e["id"], e["jp"]) for e in json.loads(p.read_text(encoding="utf-8"))["entries"]]
             for p in extract.SCRIPT.rglob("*.json")}
    assert sum(map(len, wanted.values())) > 40000
    assert found == wanted


def test_no_japanese_outside_the_spans(sources):
    by_name = {name: (layout, stem) for name, layout, stem, _ in sources}
    left = []
    for name, data in extract.files():
        if BINARY.search(name) or DEV_FILES.fullmatch(name):
            continue
        if name in by_name:
            spans = by_name[name][0](data)[0]
            if by_name[name][0] is extract.script:  # every string argument, kanji-only ones too
                for start, _, op, fields in extract.commands(data):
                    left += [(name, hex(start), op) for kind, at, value in fields
                             if kind == "s" and extract.japanese(value)
                             and not any(s.start <= at < s.end or s.start <= start < s.end for s in spans)]
            else:
                table = by_name[name][1].startswith(("omake/",))
                table &= name != "scr/opt/option.bin"  # no column names; column 0 is not drawn
                first = data.index(b"\r\n") if table else 0  # a CSV's first row is the column names
                left += [(name, *run) for run in outside(data, spans, first)
                         if name not in ("scr/img/embed.bin", "scr/opt/option.bin")  # column 0 is a key
                         or data[data.rfind(b"\n", 0, int(run[0], 16)) + 1 : int(run[0], 16)].count(b",")]
        else:
            left += [(name, at, run) for at, run in outside(data, [])
                     if not any(run in word for word in EDITOR)]
    elf = extract.executable_bytes()
    spans = extract.executable(elf)[0]
    # what is left in the executable's text area is printf lines of the developers
    for at, run in outside(elf, spans, *extract.EXE_TEXT):
        start = elf.rfind(b"\0", 0, int(at, 16)) + 1
        line = elf[start : elf.index(b"\0", start)]
        if not line.endswith(b"\n"):
            left.append(("SLPM_669.06", at, run))
    assert not left, f"{len(left)}: {left[:20]}"


def test_longer_text_keeps_jumps_and_offsets(sources):
    """Grow every string (the executable apart: it is rebuilt in place) and check what points across them."""
    for name, layout, _, data in sources:
        spans = layout(data)[0]
        if layout is extract.executable or not spans:
            continue
        texts = {f"{s.start:06x}": s.jp + "！" for s in spans}
        new = extract.rebuild(layout, data, texts)
        assert [s.jp for s in layout(new)[0]] == [s.jp + "！" for s in spans], name
        if layout is extract.script:
            old_ops, new_ops = ([op for _, op, _ in scr.parse(d) if op != 1] for d in (data, new))
            assert old_ops == new_ops, name
            cmds = extract.commands(new)
            starts = {c[0] for c in cmds}
            size = struct.unpack_from("<I", new, 4)[0]
            for _, _, _, fields in cmds:
                for kind, at, value in fields:
                    if kind != "l":
                        continue
                    target = at + 2 + value - (0x10000 if value >= 0x8000 else 0)
                    while target < size and target not in starts and new[target] == 0:
                        target += 1
                    assert target == size or target in starts, (name, hex(at))
        for stem, spec in extract.TABLES.items():
            if name == f"btl/prm/{stem}.dat":
                records, size, fields, sized = spec
                base = records * size + (2 if sized else 0)
                for record in range(records):  # every name offset still lands after a NUL
                    at = base + struct.unpack_from("<H", new, record * size)[0]
                    assert at == base or new[at - 1] == 0, (name, record)
