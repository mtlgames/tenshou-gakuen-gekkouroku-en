"""Which box each string is drawn in, and how much English fits there.

    python -X utf8 tools/boxes_px.py     every group: strings, widest Japanese, box (docs/boxes.tsv has the shots)

Widths are pixels of 24 px text (font.measure). Measured in the marker build (tools/marker.py)."""
import json
import re
from collections import defaultdict
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parents[1]


class Box(NamedTuple):
    group: str
    width: int        # of one line
    lines: int = 0    # 0 = as many as the Japanese has
    chars: int = 999  # bytes in all that the engine or the string's place can hold
    wraps: bool = False  # the engine breaks the lines itself, at spaces: no [n]


FORMAT = re.compile(r"%(?:[-.0-9]*[a-z])")  # filled in by the game: number, name


def lines_of(jp):
    return jp.removesuffix("[n]").split("[n]")


def jp_width(jp):
    """Width of the widest line of the Japanese: half cells of 12 pixels. A reading and its kanji's count are not drawn."""
    jp = re.sub(r"\(rubi@[^@]*@\d+\)|\(color@\d+\)", "", jp)
    return max(12 * len(re.sub(r"\[[^\]]*\]", "", part).encode("cp932")) for part in jp.split("[n]"))


def budgets(e, box):
    """Pixels of each line the English may use; 0 = blank in the Japanese (a heading and the space under it)."""
    if box.lines:
        return [box.width] * box.lines
    return [box.width if line else 0 for line in lines_of(e["jp"])]


RAGGED = 60  # room lost at the end of a line that breaks at a space
PAGE = 191 # bytes of one page of dialogue in the backlog
DIALOGUE = Box("dialogue", 450, 3, PAGE)  # the arrow for the next page is at 455

# (width, lines) of each other box.
BOXES = {
    "choice": (456, 1), "place name": (216, 1), "speaker name": (120, 1), "chapter place": (216, 1),
    "battle title": (560, 1), "battle condition": (330, 1), "character name": (96, 1), "item name": (168, 1), "skill name": (168, 1),
    "description": (264, 2),
    "album title": (480, 1), "music title": (300, 1), "extras text": (456, 0), "extras name": (360, 1),
    "dictionary name": (170, 1), "profile": (200, 10),
    "form of address": (76, 1), "phrase": (456, 1), "prize name": (144, 1), "config help": (456, 1), "config test": (300, 1),
    "battle menu": (120, 0), "battle question": (400, 1), "battle message": (456, 1), "stat message": (200, 1), "stat name": (100, 1),
    "result menu": (120, 0), "result label": (96, 1), "result number": (220, 1),
    "menu help": (560, 1), "equipment slot": (168, 1), "map place": (192, 1), "question": (456, 1),
    "name prompt": (560, 1), "name label": (110, 1), "name menu": (48, 1),
    "condition": (120, 1), "yes or no": (72, 0), "squad menu": (104, 0), "squad text": (240, 1), "squad info": (165, 1),
    "shop message": (456, 0), "card message": (560, 0), "save slot": (130, 1), "save chapter": (110, 1),
    "save level": (98, 1), "extras menu": (120, 1), "chapter name": (120, 1),
    "extras locked": (240, 1), "floor label": (72, 1),
}

MENU = 255  # a text menu holds that many bytes (0x17FAF8)
CHARS = {"choice": 38, "card message": MENU, "shop message": MENU, "question": MENU, "description": 159,
         "config help": 39, "chapter place": 18, "place name": 95, "form of address": 31, "phrase": 63, "extras text": 650,
         "extras name": 511, "dictionary name": 511, "profile": 511, "album title": 511, "music title": 511}  # buffers of the CSV readers and of the save

FILLS = {"save chapter": "18", "condition": "", "name prompt": "Nickname  ", "squad info": "mmmmm"}  # %s in these is this at its widest, not a name; "": has its own box

# Executable strings by file offset: from, up to, group (None: not translated).
EXE = (
    (0xD6D70, 0xD6E00, None),               # developer's file errors
    (0xD76C8, 0xD77F0, None),               # developer's test of vertical text and readings
    (0xD8428, 0xD8608, "battle menu"),
    (0xD8608, 0xD8630, "battle question"),
    (0xDA458, 0xDA600, "battle message"),
    (0xDA600, 0xDA630, "stat message"),     # follow "%s's <stat>" on one line
    (0xDA630, 0xDA6E0, "battle message"),
    (0xDA6E0, 0xDA928, None),               # "bad value": can't happen
    (0xDA928, 0xDA958, None),               # nothing uses it
    (0xDA958, 0xDA980, "battle question"),
    (0xDC640, 0xDC678, "question"),
    (0xDC678, 0xDC720, "menu help"),
    (0xDD8B0, 0xDD8E0, "equipment slot"),
    (0xDD8E0, 0xDD8F0, None),               # question marks
    (0xDDEA0, 0xDDED8, "question"),
    (0xDDED8, 0xDDF50, "menu help"),
    (0xDDFD8, 0xDE100, "map place"),
    (0xDE250, 0xDE268, "question"),
    (0xDE268, 0xDE278, "name label"),
    (0xDE278, 0xDE2B0, "name prompt"),
    (0xDE348, 0xDE880, None),               # developer's pages (0x163400)
    (0xDE880, 0xDE890, "config test"),
    (0xDECE0, 0xDF2D8, None),               # developer's memory card log
    (0xDF3D0, 0xDF3F0, "condition"),
    (0xDF3F0, 0xDF410, "question"),
    (0xDF410, 0xDF420, "yes or no"),
    (0xDF420, 0xDF440, "question"),
    (0xDF8A8, 0xDF8E8, "squad menu"),
    (0xDF8E8, 0xDF908, "squad text"),
    (0xDF908, 0xDF930, "squad info"),
    (0xDF990, 0xDF9B0, "squad text"),
    (0xDF9B0, 0xDF9C8, "squad menu"),
    (0xDF9D8, 0xDFBB8, "shop message"),
    (0xE01F8, 0xE0E68, "card message"),
    (0xE0EB0, 0xE0EC0, None),               # save title in the console's own browser: full-width only
    (0xE0F30, 0xE0F40, "yes or no"),
    (0xE0F40, 0xE0F60, "save slot"),
    (0xE0F88, 0xE0FA0, None),               # kanji digits, no longer used (asm/text.asm)
    (0xE0FE0, 0xE11E0, "card message"),
    (0xE1320, 0xE1338, None),               # digits, copied two bytes at a time
    (0xE1338, 0xE1348, "save level"),
    (0xE1410, 0xE1420, "yes or no"),
    (0xE14B0, 0xE14D0, "card message"),
    (0xE1628, 0xE16C8, "menu help"),
    (0xE16C8, 0xE16E8, "save slot"),
    (0xE16E8, 0xE1720, "card message"),
    (0xE1E30, 0xE1E58, None),               # dashes
    (0xE1E58, 0xE1E68, "result number"),
    (0xE1E68, 0xE1E90, "question"),
    (0xE1F30, 0xE1F60, "result number"),
    (0xE1F80, 0xE1FC0, "result menu"),
    (0xE2060, 0xE2170, "menu help"),
    (0xE2170, 0xE21D0, "extras menu"),
    (0xE21F0, 0xE2280, "chapter name"),
    (0xE22E0, 0xE2330, "chapter name"),
    (0xE2330, 0xE23C0, None),               # character names 0x186730 copies and nothing reads
    (0xE24F8, 0xE2510, None),               # question marks
    (0xE25E8, 0xE2600, "extras name"),
    (0xE2670, 0xE2680, None),               # question marks
    (0xE26A0, 0xE26B0, "extras locked"),
    (0xE2D08, 0xE2D20, "question"),
    (0xE3040, 0xE3050, None),               # the hero's nickname: asm/text.asm
    (0xE6348, 0xE63B0, None),               # the test of vertical text
    (0xE66B8, 0xE66E8, "stat name"),
    (0xE66E8, 0xE66F8, "stat message"),     # "%s's", then the stat, then "%s rose"
    (0xE6870, 0xE6A00, "speaker name"),
    (0xE6A00, 0xE6A08, "floor label"),
    (0xE6DBE, 0xE6DD0, None),               # not text
    (0xE6FD0, 0xE6FE0, "equipment slot"),
    (0xE7200, 0xE7270, "map place"),
    (0xE7290, 0xE7468, None),               # birthday and blood type: no code uses them
    (0xE7468, 0xE7470, "name menu"),
    (0xE7470, 0xE7488, None),
    (0xE7498, 0xE74A8, "name label"),
    (0xE74A8, 0xE74D8, "name menu"),
    (0xE74E0, 0xE7680, None),               # developer's pages
    (0xE7720, 0xE7730, None),               # developer's log
    (0xE7778, 0xE7780, "squad text"),
    (0xE7800, 0xE7810, "yes or no"),
    (0xE7810, 0xE7820, "result label"),
    (0xE789F, 0xE78B0, None),               # kanji digits
    (0xE78C0, 0xE78C8, "save chapter"),
    (0xE7970, 0xE79C0, "result label"),
    (0xE79D8, 0xE7A60, "chapter name"),
    (0xE7A70, 0xE7AA0, "chapter name"),
    (0xE7B68, 0xE7B70, "extras locked"),
    (0xE7C00, 0xE7C10, None),               # the hero's name: asm/text.asm
)


def named(group):
    width, lines = BOXES[group]
    return Box(group, width, lines, CHARS.get(group, 999))


def box(stem, e):
    """The box of a script/ entry; None = it stays Japanese."""
    kind, folder = e["kind"], stem.partition("/")[0]
    if stem == "exe":
        group = next(g for a, b, g in EXE if a <= int(e["id"], 16) < b)
        return group and named(group)
    if kind == "dlg":
        return DIALOGUE
    if folder == "omake":
        file = stem.partition("/")[2]
        if file.startswith("album"):
            return named("album title")
        if file.startswith("bgm"):
            return named("music title")
        if file.startswith(("person", "term")):
            if kind == "name":
                return named("dictionary name" if file.startswith("person") else "extras name")
            return named("profile" if kind == "profile" else "extras text")
        if file == "gg":
            return named("prize name" if e["kind"] == "name" else "phrase")
        return named({"embed": "form of address", "option": "config help"}[file])
    return named({"choice": "choice", "place": "place name", "name": "speaker name", "caption": "chapter place",
                  "title": "battle title", "goal": "battle condition", "desc": "description",
                  "item": {"prm/syschr": "character name", "prm/sysitm": "item name"}.get(stem, "skill name")}[kind])


def entries():
    """(script/ stem, entry) of every string."""
    for path in sorted((ROOT / "script").rglob("*.json")):
        stem = path.relative_to(ROOT / "script").with_suffix("").as_posix()
        for e in json.loads(path.read_text(encoding="utf-8"))["entries"]:
            yield stem, e


if __name__ == "__main__":
    found = defaultdict(list)
    for stem, e in entries():
        b = box(stem, e)
        found[b and b.group].append((jp_width(e["jp"]), stem, e["id"], b))
    for group, rows in sorted(found.items(), key=str):
        width, stem, at, b = max(rows, key=lambda r: r[0])
        print(f"{group}: {len(rows)} strings, widest {width} ({stem} {at}), box {b and b[1:]}")
