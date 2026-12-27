"""The width gate: every text group has a box measured in game, and no English line is wider than its box.

    python -X utf8 tools/width_gate.py            export work/text.tsv, run the skill's boxes.py, lint the English
    python -X utf8 tools/width_gate.py --marker   also build build/marker.iso and boot it (~1 min)

The groups and widths are in tools/boxes_px.py; docs/boxes.tsv has one row and one shot for each group."""
import re
import subprocess
import sys
from functools import cache

import boxes_px
import exe
import extract
import font

ROOT = boxes_px.ROOT
TEXT, BOXES = "work/text.tsv", "docs/boxes.tsv"
# What the game fills in, at its widest: the chosen place, the hero's name and form of address, a name of his or a prize
INSERTS = ((re.compile(r"\[c:600500\]"), "m" * 11), (re.compile(r"\[c:61[0-9a-f]*\]"), "m" * 12), (re.compile(r"\[c:60[0-9a-f]*\]"), "m" * 8))
RUBY = re.compile(r"\(rubi@[^@]*@\d+\)|\(color@\d+\)")
TAMAGAMI = re.compile(r"^(Manual|Automatic) Tamagami:")
COMMAND = re.compile(r"\[[^\]]*\]")
PLACEHOLDER = re.compile(r"\{[^}]*\}?")  # a translators' marker that tlform.expand could not fill
# Names the developers typed where the same line of the parallel battle has the code for what the speaker calls the hero.
SLIPS = {"（★結崎★）": "[c:610100]", "わかったか、草凪。": "わかったか、[c:610400]。"}


def widest(m, group):
    """What the game can put in place of a printf conversion."""
    if m[0].endswith("s"):
        return boxes_px.FILLS.get(group, "m" * 8)
    return "0" * int(re.sub(r"\D", "", m[0]) or 3)


def tagged(text):
    """The category of a tamagami skill's description goes into the condensed letters: it leaves the two lines to the skill."""
    return TAMAGAMI.sub(lambda m: font.condensed(m[0]), text)


def shown(line, group=""):
    """The line as drawn, with wide names in place of the codes."""
    if group == "description":
        line = tagged(line)
    line =boxes_px.FORMAT.sub(lambda m: widest(m, group), RUBY.sub("", line))
    for code, wide in INSERTS:
        line = code.sub(wide, line)
    return COMMAND.sub("", line)


def measure(line, group=""):
    return font.measure(shown(line, group))


def wrapped(text, width):
    """Lines as wrap_to of asm/text.asm breaks them."""
    lines = [""]
    for word in text.split(" "):
        longer = f"{lines[-1]} {word}".lstrip()
        if font.measure(longer) > width and lines[-1]:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


CONDENSED = {"speaker name", "character name", "item name", "skill name", "dictionary name", "extras name", "prize name", "map place",
             "place name", "album title", "music title", "squad menu", "squad info", "result label", "name label", "name menu"}


def fitted(stem, e):
    """The English as the build stores it: a name or menu line too wide for its box goes into the condensed letters."""
    box, en = boxes_px.box(stem, e), e["en"]
    lines = en.split("[n]")
    if box and box.group == "description":
        return tagged(en)
    if box and box.group in CONDENSED and en.isascii() and "%" not in en and not any("[" in line for line in lines):
        return "[n]".join(font.condensed(line) if font.measure(line) > box.width else line for line in lines)
    return en


@cache
def fixed_strings():
    """{id: bytes} of the executable's strings that can't move (tools/exe.py)."""
    data = extract.executable_bytes()
    return {f"{s.start:06x}": exe.room(data, s) for s, _, _, why in exe.plan(data) if why}


def problems(stem, e):
    """What is wrong with the English of an entry."""
    box, where, jp, en = boxes_px.box(stem, e), f"{stem} {e['id']}", e["jp"], e["en"]
    if not en:
        return
    if box is None:
        yield f"{where}: must stay Japanese (tools/boxes_px.py says why)"
        return
    if left := PLACEHOLDER.findall(en):
        yield f"{where}: {left} would show as typed: the Japanese of this line has no such command"
    if en.endswith("[n]") != jp.endswith("[n]"):
        yield f"{where}: [n] at the end differs from the Japanese"
    if boxes_px.FORMAT.findall(en) != boxes_px.FORMAT.findall(jp):
        yield f"{where}: %-codes differ from the Japanese"
    for slip, code in SLIPS.items():
        jp = jp.replace(slip, code)
    codes = [sorted(set(re.findall(r"\[c:[^\]]*\]", t))) for t in (en, jp)]
    if not set(codes[0]) <= set(codes[1]):
        yield f"{where}: [c:..] codes not in the Japanese: {codes[0]}"
    en = fitted(stem, e)
    size = len(extract.encode(en, e["kind"] == "dlg"))
    if size > (most := min(box.chars, fixed_strings().get(e["id"], 999) if stem == "exe" else 999)):
        yield f"{where}: {size} bytes, room for {most}"
    budgets = boxes_px.budgets(e, box)
    if box.wraps and "[" in en:
        yield f"{where}: no codes in a text that wraps by itself"
    lines = wrapped(en, box.width) if box.wraps else boxes_px.lines_of(en)
    if len(lines) > len(budgets):
        yield f"{where}: {len(lines)} lines, room for {len(budgets)}"
    for line in lines:
        if (width := measure(line, box.group)) > box.width:
            yield f"{where}: {width} pixels wide, {box.group} holds {box.width}: {line}"


def main(marker=False):
    rows, bad = [], []
    for stem, e in boxes_px.entries():
        bad += problems(stem, e)
        if box := boxes_px.box(stem, e):
            rows.append("\t".join((f"{stem}:{e['id']}", box.group, *(e[k].replace("[n]", "\\n") for k in ("jp", "en")))))
    (ROOT / "work").mkdir(exist_ok=True)
    (ROOT / TEXT).write_text("\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(bad[:50]) or f"English lines: ok ({len(rows)} strings)")
    steps = [["tools/skill.py", "boxes.py", TEXT, BOXES]]
    if marker:
        steps += [["tools/marker.py"], ["tools/smoke.py", "build/marker.iso"]]
    failed = [s for s in steps if subprocess.run([sys.executable, "-X", "utf8", *s], cwd=ROOT).returncode]
    return bool(bad or failed)


if __name__ == "__main__":
    sys.exit(main("--marker" in sys.argv[1:]))
