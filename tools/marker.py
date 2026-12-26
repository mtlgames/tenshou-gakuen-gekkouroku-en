"""Marker build: every string replaced by its id and filler text up to its budget, to see which box shows what.

usage: python -X utf8 tools/marker.py [STEM ...]   # -> build/marker.iso; STEM: only these script/ files (prefix)

printf conversions, readings and [c:..] commands (names, effects) stay, in order. The budgets are the boxes of
tools/boxes_px.py."""
import re
import sys
from collections import defaultdict

import boxes_px
import build
import font
import width_gate

OUT = build.ROOT / "build/marker.iso"
FILLER = "Quick wizards jump over the lazy dogs, mixing five boxes of quality ink while kids laugh and play".split()
SCRIPT_ROOM = 14000  # bytes of filler in a script: more pushes its jumps past the 32 KB they can be


def line(start, width, room, seed, group):
    """start plus filler words up to width pixels and room bytes."""
    out, width, room = start, width - width_gate.measure(start, group), room - len(start.encode("cp932"))
    for i in range(200):
        word = (" " if out else "") + FILLER[(seed + i) % len(FILLER)]
        if font.measure(word) > width or len(word) > room:
            break
        out, width, room = out + word, width - font.measure(word), room - len(word)
    # single letters up to the edge, so the shot shows the last usable pixel
    return out + "x" * max(0, min(width // font.widths()[ord("x")], room))


def marker(stem, e, bare=False):
    box, jp = boxes_px.box(stem, e), e["jp"]
    name = e["id"].lstrip("0") or "0"
    keep = [*boxes_px.FORMAT.findall(jp), "".join(re.findall(r"\[c:[^\]]*\]", jp))]
    first = " ".join(filter(None, [name, *keep]))
    if width_gate.measure(first, box.group) > box.width:
        first = " ".join(filter(None, keep)) or name[-4:]
    if bare:
        return first + "[n]" * jp.endswith("[n]")
    seed, budgets = int(e["id"], 16) % len(FILLER), boxes_px.budgets(e, box)
    room = box.chars // len(budgets) - 2
    if box.wraps:
        return line(first, sum(budgets) - boxes_px.RAGGED * (len(budgets) - 1), box.chars, seed, box.group)
    text = "[n]".join(line(first if i == 0 else "", w, room, seed + 7 * i, box.group) if w else "" for i, w in enumerate(budgets))
    return text + "[n]" * jp.endswith("[n]")


def texts(only=()):
    out, dialogue = {}, defaultdict(list)
    for stem, e in boxes_px.entries():
        if (not only or stem.startswith(tuple(only))) and boxes_px.box(stem, e):
            out.setdefault(stem, {})[e["id"]] = marker(stem, e)
            if e["kind"] == "dlg":
                dialogue[stem].append(e)
    for stem, found in dialogue.items():
        step = 1 + sum(len(out[stem][e["id"]]) for e in found) // SCRIPT_ROOM
        out[stem] |= {e["id"]: marker(stem, e, bare=True) for i, e in enumerate(found) if i % step}
    return out


if __name__ == "__main__":
    build.build(build.WORK, OUT, *build.english(texts(sys.argv[1:]), build.WORK))
    print(f"built {OUT.relative_to(build.ROOT)}")
