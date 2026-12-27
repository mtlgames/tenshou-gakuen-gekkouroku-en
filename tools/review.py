"""Independent review of the translation by the review agent (docs/decisions.md D9), several at once.

    python -X utf8 tools/review.py b012 b013+b014 ...     one review per argument -> work/tl/review/<argument>.md
    python -X utf8 tools/review.py story [CHAPTER ...]    story pass of the chapters (work/qa/story/chapters/<CHAPTER>.txt; none
                                                          named: all) without a current verdict -> work/qa/story/reports/, verdicts/
    python -X utf8 tools/review.py settle                 second look at the Critical and Important findings of the batch reviews
                                                          whose line has no verdict as it is now -> docs/settled.tsv; prints the open

A review whose pairs haven't changed since is skipped. The findings are printed as a count; read the files. A chapter that
was reviewed before gets its last report back, to judge whether its findings are settled."""
import hashlib
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import batches
import findings

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/tl/review"
STORY = ROOT / "work/qa/story"
AGENT = "codex"


def run(*args, **more):
    return subprocess.run([sys.executable, "-X", "utf8", *map(str, args)], cwd=ROOT, capture_output=True, **more)


def ask(task, brief, kind, text, out):
    """The agent's report in the file out; an error message if there is none."""
    prompt = "\n\n".join([task + " Everything you need is below; don't look for other files. Give every finding with its id.",
                          *(f"===== {p} =====\n" + (ROOT / p).read_text("utf-8")
                            for p in (brief, "glossary.md", "docs/style-reference.md", "docs/synopsis.md")),
                          f"===== {kind} =====\n" + text])
    r = run("tools/skill.py", "review_agent.py", AGENT, "--out", out, input=prompt.encode())
    return f"FAILED {r.stderr.decode('utf-8', 'replace')[-300:]}" if r.returncode else ""


def review(name):
    pairs, out, note = OUT / f"{name}.pairs", OUT / f"{name}.md", OUT / f"{name}.sha1"
    run("tools/batches.py", "pairs", *name.split("+"), "--out", pairs, check=True)
    stamp = hashlib.sha1(pairs.read_bytes()).hexdigest()
    if out.exists() and note.exists() and note.read_text() == stamp:
        return f"{name}: reviewed before"
    if bad := ask("Review this batch.", "docs/reviewer-brief.md", "pairs file", pairs.read_text("utf-8"), out):
        return f"{name}: {bad}"
    note.write_text(stamp)
    text = out.read_text("utf-8")
    return f"{name}: {len(re.findall(r'^[-*\d.]+ .*[0-9a-f]{6}', text, re.M))} findings"


def chapter(name):
    old = sorted((STORY / "reports").glob(f"{name}.*.md"))
    out = STORY / "reports" / f"{name}.{len(old) + 1}.md"
    task = "Review this chapter."
    if old:
        task = ("Second look at a chapter whose review follows; its findings were checked against the Japanese and settled, by the "
                "suggested wording or another. Report a finding again only if it is still a Critical or Important fault, and new ones "
                "only if they are Critical or Important.\n\n===== last review =====\n" + old[-1].read_text("utf-8") + "\n===== end =====\n\n")
        if (why := STORY / f"reports/{name}.settled.txt").exists():     # written by hand: findings turned down, and why
            task += "===== turned down =====\n" + why.read_text("utf-8") + "\n===== end =====\n\n"
    if bad := ask(task, "docs/story-reviewer-brief.md", "chapter file", (STORY / f"chapters/{name}.txt").read_text("utf-8"), out):
        out.unlink(missing_ok=True)
        return f"{name}: {bad}"
    r = run("tools/skill.py", "qa_gate.py", "verdict", out, STORY / f"verdicts/{name}.tsv")
    return f"{name}: " + ("FAILED " if r.returncode else "") + r.stdout.decode("utf-8", "replace").strip()


SECOND_LOOK = """Second look at findings of a translation review (a Japanese PS2 game into English). Each report below is followed by its
lines: id, Japanese, the English the reviewer read ("was") and the English now. For every listed id decide whether the English
now answers EVERY Critical or Important finding the report has on that id, also those given for a group of ids. The suggested
wording isn't needed, only that the fault is gone. That the line changed proves nothing: check the disputed word itself.
Don't raise anything new. The glossary is binding: a wording it asks for is no fault.
Answer with one line per id and nothing else, four columns with " | " between them:
id | settled or open | the finding, in a few words | how the English now answers it, or what is still wrong"""


def settle(size=40):
    """Critical and Important findings without a reason or a verdict on the line as it is now go to the review agent."""
    entries, todo = batches.index(), {}
    for _, i, where in (f for f in findings.unsettled(entries) if f[0] != "minor"):
        todo.setdefault(where.rsplit(":", 1)[0], {})[i] = None
    read = {p.name: (p, was) for p, was in findings.reports()}
    chunks, count = [[]], 0
    for name, ids in todo.items():
        if count and count + len(ids) > size:
            chunks.append([])
            count = 0
        count += len(ids)
        path, was = read[name]
        report = re.split(r"(?mi)^[#*\s]*minor\b", path.read_text("utf-8"))[0]
        chunks[-1].append((f"===== report {name} =====\n{report}\n===== its lines =====\n" + "\n".join(
            f"{i} | {entries[i]['speaker']} | {entries[i]['jp']}\n   was: {was.get(i, '?')}\n   now: {entries[i]['en']}" for i in ids), list(ids)))
    out = ROOT / "work/tl/settle"
    out.mkdir(parents=True, exist_ok=True)

    def look(job):
        n, chunk = job
        prompt = "\n\n".join([SECOND_LOOK, "===== glossary.md =====\n" + (ROOT / "glossary.md").read_text("utf-8"), *(text for text, _ in chunk)])
        r = run("tools/skill.py", "review_agent.py", AGENT, "--out", out / f"{n:02}.md", input=prompt.encode())
        if r.returncode:
            return [], f"FAILED {n}: {r.stderr.decode('utf-8', 'replace')[-300:]}"
        rows = [[c.strip(" `\t") for c in line.split(" | ", 3)] for line in (out / f"{n:02}.md").read_text("utf-8").splitlines()]
        asked = {i for _, ids in chunk for i in ids}
        rows = [r for r in rows if len(r) == 4 and r[0] in asked and r[1] in ("settled", "open")]
        lost = asked - {r[0] for r in rows}
        return rows, f"FAILED {n}: no verdict on {' '.join(sorted(lost))}" if lost else f"{n}: {len(asked)} lines"

    done, still = {r[0]: r for r in batches.read_tsv(findings.SETTLED)[1:]} if findings.SETTLED.exists() else {}, []
    with ThreadPoolExecutor(5) as pool:
        for rows, note in pool.map(look, enumerate(chunks) if todo else ()):
            print(note, flush=True)
            still += [r for r in rows if r[1] == "open"] + ([[note]] if "FAILED" in note else [])
            for i in {r[0] for r in rows} - {r[0] for r in rows if r[1] == "open"}:
                why = "; ".join(f"{r[2]}: {r[3]}" for r in rows if r[0] == i).replace("\t", " ")
                done[i] = [i, batches.digest(entries[i]["en"]), why]
    text = ["id\tdigest\twhy", *("\t".join(done[i]) for i in sorted(done))]
    findings.SETTLED.write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")
    print("\n".join(" | ".join(r) for r in still) or "every finding is settled")
    return bool(still)


def stale():
    """The chapters without a current verdict, from the script as it is now."""
    run("tools/batches.py", "chapters", check=True)
    run("tools/skill.py", "qa_gate.py", "init", STORY / "manifest.tsv", STORY / "chapters", "--glob", "*.txt", check=True)
    (STORY / "reports").mkdir(exist_ok=True)
    listed = run("tools/skill.py", "qa_gate.py", "todo", STORY / "manifest.tsv", STORY / "verdicts", "--size", 1).stdout.decode("utf-8")
    return [p.stem for p in sorted((STORY / "chapters").glob("*.txt")) if re.search(rf"\b{p.stem}\b", listed)]


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names, job = sys.argv[1:], review
    if names == ["settle"]:
        sys.exit(settle())
    if names[:1] == ["story"]:
        names, job = [n for n in stale() if n in names or not names[1:]], chapter
    failed = False
    with ThreadPoolExecutor(5) as pool:
        for line in pool.map(job, names):
            print(line, flush=True)
            failed |= "FAILED" in line
    sys.exit(failed)
