"""Findings of the batch reviews (work/tl/review/*.md) that nobody settled: the English is still what the reviewer read, and
docs/findings.tsv gives no reason to keep it.

    python -X utf8 tools/findings.py [critical|important|minor]     the open ones: severity, id, report:line (exit 1 if any)
    python -X utf8 tools/findings.py polish     rewrites the list of docs/polish.md: every Minor by id, reworded since or kept and why

docs/findings.tsv: severity, id, why the line stays as it is."""
import re
import sys
from pathlib import Path

import batches

REASONS = batches.ROOT / "docs/findings.tsv"
POLISH = batches.ROOT / "docs/polish.md"
MARK = "## Minors of the batch reviews (written by `tools/findings.py polish`)"
ID = r"`?\w[\w/]*:[0-9a-f]{6}`?"
LEAD = re.compile(rf"[\s|*\-\d.]*((?:{ID}(?:[\s,/;&*+]|and)*)+)")  # a finding starts with its ids; later ones are only mentioned
LEVEL = re.compile(r"[#*\s]*(critical|important|minor)\b", re.I)


def parse(report):
    """[(severity, id, line number)] of a report."""
    level, out = None, []
    for n, line in enumerate(report.splitlines(), 1):
        if m := LEVEL.match(line):
            level = m[1].lower()
        elif level and (m := LEAD.match(line)):
            out += [(level, i.strip("`"), n) for i in re.findall(ID, m[1])]
    return out


def reasons():
    return {tuple(r[:2]) for r in batches.read_tsv(REASONS)[1:] if len(r) == 3 and r[2].strip()} if REASONS.exists() else set()


def unsettled(entries):
    """[(severity, id, "report.md:line")]"""
    kept, out = reasons(), []
    for hashes in sorted((batches.TL / "review").glob("*.pairs.hashes")):
        report = hashes.with_name(hashes.name.removesuffix(".pairs.hashes") + ".md")
        read = {r[0]: r[1] for r in batches.read_tsv(hashes)}
        for level, i, n in parse(report.read_text(encoding="utf-8")) if report.exists() else ():
            if i in entries and read.get(i) == batches.digest(entries[i]["en"]) and (level, i) not in kept:
                out.append((level, i, f"{report.name}:{n}"))
    return list(dict.fromkeys(out))


def polish(entries):
    """docs/polish.md: what became of every Minor of the batch reviews, one line per id."""
    why = {r[1]: r[2] for r in batches.read_tsv(REASONS)[1:] if r[0] == "minor"}
    still_open = {i: where for level, i, where in unsettled(entries) if level == "minor"}
    was = {}
    for pairs in sorted((batches.TL / "review").glob("*.pairs")):
        report = pairs.with_suffix(".md")
        minor = {i for level, i, _ in parse(report.read_text(encoding="utf-8")) if level == "minor"} if report.exists() else ()
        for i, en in re.findall(rf"^(?:>>|  ) ({ID}) \|.*\n   (.*)$", pairs.read_text(encoding="utf-8"), re.M):
            if i in minor and i in entries:
                was[i] = en
    out = []
    for i, old in sorted(was.items()):
        now = entries[i]["en"]
        if i in still_open:
            out.append(f"- [ ] `{i}`: open, {still_open[i]}")
        elif i in why:
            out.append(f"- [x] `{i}`: kept “{now}”: {why[i]}")
        else:
            out.append(f"- [x] `{i}`: reworded, was “{old}”, now “{now}”")
    return out


if __name__ == "__main__":
    if sys.argv[1:] == ["polish"]:
        lines = polish(batches.index())
        head = POLISH.read_text(encoding="utf-8").split(MARK)[0]
        POLISH.write_text(head + MARK + "\n\n" + "\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        left = sum(x.startswith("- [ ]") for x in lines)
        print(f"{len(lines)} Minors, {left} open")
        sys.exit(bool(left))
    found = [f for f in unsettled(batches.index()) if f[0] in sys.argv[1:] or not sys.argv[1:]]
    print("\n".join("\t".join(f) for f in found) or "no open finding")
    sys.exit(bool(found))
