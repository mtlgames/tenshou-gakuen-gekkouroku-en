"""Which of the player's replies a line answers: labels for translators and reviewers, read from the jumps of the scripts.

    python -X utf8 tools/flow.py s0104      the lines of a scene with their labels

A scene's messages stand at its start, each ending in 0x15 (return); the code behind them calls them (0x14). 0x5E is the wheel
of emotions (eight jumps), 0x1100-0x1104 a choice (text, jump), 0x13 the jump back to the common part."""
import json
import sys
from functools import lru_cache

import extract

WHEEL = ("love", "friendship", "joy", "agreement", "anger", "coldness", "sadness", "no answer")
WHEEL_OP, CALL, RETURN, JUMP, CHOICES = 0x5E, 0x14, 0x15, 0x13, (0x1100, 0x1101, 0x1103, 0x1104)


def replies(data):
    """[(start, end, label)] of the parts of a script that answer one reply; a choice's own label says what it answers."""
    cmds = extract.commands(data)
    ends = {op: [c[0] for c in cmds if c[2] == op] for op in (JUMP, RETURN)}

    def after(op, place):
        return next((e for e in ends[op] if e >= place), len(data))

    out, questions, asked, said, back = [], [], {}, "", {}
    for start, end, op, fields in cmds:
        jumps = [at + 2 + v - (0x10000 if v >= 0x8000 else 0) for kind, at, v in fields if kind == "l"]
        if op == JUMP:
            back[start] = jumps[0]
        elif op == CALL and jumps:
            said = f"{extract_start(cmds, jumps[0]):06x}"
        elif op in CHOICES and jumps:
            text = next(v for kind, _, v in fields if kind == "s").decode("cp932", "replace").strip()
            asked.setdefault(jumps[0], []).append(text)
            if said:
                out.append((start, end, f"reply to {said}"))
        elif op == WHEEL_OP:
            found = {}
            for name, place in zip(WHEEL, jumps):
                found.setdefault(place, []).append(name)
            if len(found) > 1:
                questions.append(found)
    for targets in [asked, *questions]:
        places = sorted(targets)
        parts = [(place, min(after(JUMP, place), following)) for place, following in zip(places, places[1:] + [len(data)])]
        joins = {back[end] for _, end in parts if end in back}      # the last part runs into the place the others jump to
        for place, end in parts:
            out.append((place, min([end, *(j for j in joins if j > place)]), "after " + " / ".join(targets[place])))
    calls = {}
    for start, _, op, fields in cmds:
        if op == CALL:
            for kind, at, v in fields:
                if kind == "l":
                    calls.setdefault(at + 2 + v - (0x10000 if v >= 0x8000 else 0), set()).add(find(out, start))
    for place, labels in calls.items():
        if "" not in labels:
            out.append((place, after(RETURN, place), " / ".join(sorted(labels)).replace(" / after ", " / ")))
    return out


def extract_start(cmds, place):
    """The offset of the first drawing command from place on: the id of that message."""
    return next((c[0] for c in cmds if c[0] >= place and c[2] in (extract.MESSAGE, extract.RUBY, *extract.NAMES)), place)


def find(parts, at):
    inside = [(end - start, name) for start, end, name in parts if start <= at < end]
    return min(inside)[1] if inside else ""


@lru_cache(None)
def scripts():
    return {stem: data for _, _, stem, data in extract.sources() if stem.startswith(("scenario/", "battle/"))}


@lru_cache(None)
def parts(stem):
    return replies(scripts()[stem]) if stem in scripts() else []


def label(stem, key):
    """The reply that the line at this offset answers; "" for the common part."""
    return find(parts(stem), int(key, 16))


if __name__ == "__main__":
    scene = f"scenario/{sys.argv[1]}"
    for e in json.loads((extract.SCRIPT / f"{scene}.json").read_text(encoding="utf-8"))["entries"]:
        print(f"{e['id']} {label(scene, e['id']):22} {e['jp']}")
