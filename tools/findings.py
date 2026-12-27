"""Findings of the batch reviews (work/tl/review/*.md) that nobody settled: the English is still what the reviewer read, and
docs/findings.tsv gives no reason to keep it. A line with two or more Critical or Important findings needs its row there even
when it changed: the new wording may answer only one of them.

    python -X utf8 tools/findings.py [critical|important|minor]     the open ones: severity, id, report:line (exit 1 if any,
                                                or if a report has an id that is no line of the script or no finding at all)
    python -X utf8 tools/findings.py polish     rewrites the list of docs/polish.md: every Minor of the batch and story reviews
                                                by id, reworded since or kept and why

docs/findings.tsv: severity, id, why the line stays as it is, or how each of its findings was settled.
A story report NAME.N.md (work/qa/story/reports/) has the chapter as it was read beside it, NAME.N.txt."""
import re
import sys
from pathlib import Path

import batches

REASONS = batches.ROOT / "docs/findings.tsv"
POLISH = batches.ROOT / "docs/polish.md"
STORY = batches.ROOT / "work/qa/story/reports"
MARK = "## Minors of the batch and story reviews (written by `tools/findings.py polish`)"
ID = r"(?:`\w[\w/]*:[0-9a-f]{5,8}`|\w[\w/]*:[0-9a-f]{5,8}\b|`[0-9a-f]{5,8}`)"      # the short form after a declared prefix
LEAD = re.compile(rf"[\s|*\-\d.]*((?:{ID}(?:[\s,/;&*+]|and)*)+)")  # a finding starts with its ids; later ones are only mentioned
LEVEL = re.compile(r"[#*\s]*(critical|important|minor)\b", re.I)
PREFIX = re.compile(r"\bprefix\s+`(\w[\w/]*:)`")


def parse(report):
    """[(severity, id, line number)] of a report."""
    level, out = None, []
    prefix = m[1] if (m := PREFIX.search(report)) else ""
    for n, line in enumerate(report.splitlines(), 1):
        if m := LEVEL.match(line):
            level = m[1].lower()
        elif level and (m := LEAD.match(line)):
            ids = [i.strip("`") for i in re.findall(ID, m[1])]
            out += [(level, i if ":" in i else prefix + i, n) for i in ids]
    return out


def unreadable(report, entries):
    """What is wrong with a report whose findings can't be matched with the script."""
    found = parse(report)
    bad = [f"{n}: {i} is no line of the script" for _, i, n in found if i not in entries]
    if not found and re.search(r"needs fixes", report, re.I):
        bad.append("0: it asks for fixes, but no finding could be read")
    return bad


def reports():
    """(report path, what was read: {id: English}) of the batch reviews, then of the story reviews."""
    line = re.compile(rf"^(?:>>|  ) (\w[\w/]*:[0-9a-f]{{6}}) \|.*\n {{2,3}}(.*)$", re.M)
    for folder, kind in ((batches.TL / "review", ".pairs"), (STORY, ".txt")):
        for path in sorted(folder.glob("*.md")):
            read = path.with_name(path.name.removesuffix(".md") + kind)
            if read.exists():
                yield path, dict(line.findall(read.read_text(encoding="utf-8")))


def reasons():
    return {tuple(r[:2]): r[2] for r in batches.read_tsv(REASONS)[1:] if len(r) == 3 and r[2].strip()} if REASONS.exists() else {}


def unsettled(entries):
    """[(severity, id, "report.md:line")]"""
    kept, out = reasons(), []
    for hashes in sorted((batches.TL / "review").glob("*.pairs.hashes")):
        report = hashes.with_name(hashes.name.removesuffix(".pairs.hashes") + ".md")
        if not report.exists():
            continue
        read = {r[0]: r[1] for r in batches.read_tsv(hashes)}
        found = parse(report.read_text(encoding="utf-8"))
        grave = [i for level, i, _ in found if level != "minor"]
        for level, i, n in found:
            same = i in entries and read.get(i) == batches.digest(entries[i]["en"])
            if (same or level != "minor" and grave.count(i) > 1) and (level, i) not in kept:
                out.append((level, i, f"{report.name}:{n}"))
    return list(dict.fromkeys(out))


def polish(entries):
    """docs/polish.md: what became of every Minor of the reviews, one line per id."""
    why, was = {i: text for (level, i), text in reasons().items() if level == "minor"}, {}
    for path, read in reports():
        for level, i, n in parse(path.read_text(encoding="utf-8")):
            if level == "minor" and i in entries:
                was.setdefault(i, (read.get(i), f"{path.name}:{n}"))
    out = []
    for i, (old, where) in sorted(was.items()):
        now = entries[i]["en"]
        if i in why:
            out.append(f"- [x] `{i}`: kept “{now}”: {why[i]}")
        elif old is None or batches.bare(old) == batches.bare(now):
            out.append(f"- [ ] `{i}`: open, {where}")
        else:
            out.append(f"- [x] `{i}`: reworded, was “{old}”, now “{now}”")
    return out


if __name__ == "__main__":
    lines_ = batches.index()
    strange = [f"{path.name}:{bad}" for path, _ in reports() for bad in unreadable(path.read_text(encoding="utf-8"), lines_)]
    if sys.argv[1:] == ["polish"]:
        lines = polish(lines_)
        head = POLISH.read_text(encoding="utf-8").split("## Minors of the batch")[0]
        POLISH.write_text(head + MARK + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        left = sum(x.startswith("- [ ]") for x in lines)
        print("\n".join(strange + [f"{len(lines)} Minors, {left} open"]))
        sys.exit(bool(left or strange))
    found = [f for f in unsettled(lines_) if f[0] in sys.argv[1:] or not sys.argv[1:]]
    print("\n".join(strange + ["\t".join(f) for f in found]) or "no open finding")
    sys.exit(bool(found or strange))
