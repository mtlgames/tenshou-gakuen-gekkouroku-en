"""Shows every script line once in the game's own box and logs it, for the skill's textcover.py; pictures of some of them.

    python -X utf8 tools/debug/walk.py ISO [--out work/qa/walk] [--every 12] [--jobs 4] [STEM...]
    python -X utf8 tools/debug/walk.py ISO --out work/qa/choices --kind choice --every 1      every choice, with a picture

ISO must hold script/ as it is now. STEM is a file of script/, such as scenario/s0104; none named: all, without those that
are as in their last run. Each distinct line is shown at its first place only. Writes OUT/strings.tsv (id, number),
OUT/<stem>/log.txt ("TEXT number") and run*/t<number>.png of every --every-th line and of the widest one. The boxes are those of the scene the script
starts with: battle lines are drawn in the dialogue box of the story."""
import argparse
import hashlib
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import batches  # noqa: E402
import extract  # noqa: E402
import iso9660  # noqa: E402
import width_gate  # noqa: E402

BLANK, VOICE, WAIT = 0x01, 0x03, 0x15
EMU = [sys.executable, "-X", "utf8", "tools/skill.py", "emu.py"]


def scripts(iso):
    """{stem: (path on the disc, original bytes, bytes in iso)} of every script."""
    with open(arc.ISO, "rb") as a, open(iso, "rb") as b:
        perm = arc.permutation(a)
        there = next(lba for path, lba, _, _ in iso9660.listing(b) if path == "/OUT.BIN")
        built = {e[0]: e for e in arc.entries(arc.header(b, there, perm))}
        return {stem: (name, old, arc.read(b, there, built[name], perm)) for name, layout, stem, old in extract.sources()
                if layout is extract.script}


def items(old, new, wanted):
    """[(ids, first offset, offset after)] in the new script, and the offset of a wait command. wanted: {id: English}"""
    spans, grown, places = extract.script(old)[0], 0, []
    english = {e["id"]: e for e in wanted["entries"]}
    for s in spans:
        i = f"{s.start:06x}"
        text = width_gate.fitted(wanted["stem"], english[i]) if english[i]["en"] else ""
        size = len(extract.stored(s, text)) if text else s.end - s.start
        places.append((i, s.start + grown, s.start + grown + size))
        grown += size - (s.end - s.start)
    cmds, out = extract.commands(new), {}
    starts = [c[0] for c in cmds]
    for i, start, end in places:
        if i not in wanted["ids"]:
            continue
        k = max(n for n, at in enumerate(starts) if at <= start)
        stop = next((c[1] for c in cmds[k:] if c[1] >= end), len(new))
        while k and (cmds[k - 1][2] == VOICE or cmds[k - 1][2] == BLANK and cmds[k - 1][3][0][2] == b"\n"):
            k -= 1
        ids = out.setdefault((starts[k], stop), [])
        ids.append(i)
    hold = next((c[0] for c in cmds if c[2] == WAIT), None)
    return [(ids, *at) for at, ids in out.items()], hold


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("iso")
    ap.add_argument("--out", default="work/qa/walk")
    ap.add_argument("--every", type=int, default=12)
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--kind", help="only lines of this kind (choice, ...); give it its own --out")
    ap.add_argument("stems", nargs="*")
    a = ap.parse_intermixed_args()
    out = ROOT / a.out
    out.mkdir(parents=True, exist_ok=True)
    stamp = str((ROOT / a.iso).stat().st_mtime_ns)

    wanted, numbers = {}, {}
    docs = {stem: doc for stem, _, doc in batches.load()}
    found = scripts(ROOT / a.iso)
    for u in batches.index().values():
        stem, e = u["places"][0]
        if stem in found and u["en"] and a.kind in (None, e["kind"]):
            wanted.setdefault(stem, {"stem": stem, "ids": set(), "entries": docs[stem]["entries"]})["ids"].add(e["id"])
            numbers[stem, e["id"]] = int(hashlib.sha1(f"{stem}:{e['id']}".encode()).hexdigest()[:12], 16)  # the same in every build
    assert len(set(numbers.values())) == len(numbers)
    (out / "strings.tsv").write_text("".join(f"{s}:{i}\t{n:x}\n" for (s, i), n in numbers.items()), encoding="utf-8", newline="\n")

    menu = out / "menu"
    if not (menu / "ok").exists() or (menu / "ok").read_text() != stamp:
        shutil.rmtree(menu, ignore_errors=True)
        subprocess.run([*EMU, a.iso, "--out", menu, "--script", "tools/debug/warp.lua", "--var", "SCENE='titlemenu'",
                        "--frames", "2900", "--state-out", menu / "menu.p2s", "--timeout", "1800"],
                       cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        (menu / "ok").write_text(stamp)

    def walk(stem):
        run = out / stem.replace("/", "_")
        name, old, new = found[stem]
        stamp = hashlib.sha1(new).hexdigest()       # a script that didn't change keeps its run
        if (run / "ok").exists() and (run / "ok").read_text() == stamp and not a.stems:
            return None
        rows, hold = items(old, new, wanted[stem])
        if hold is None:
            return f"{stem}: no wait command, {sum(len(r[0]) for r in rows)} lines not shown"
        shutil.rmtree(run, ignore_errors=True)
        run.mkdir(parents=True, exist_ok=True)  # Windows may still hold the folder it was told to delete
        widest = max(rows, key=lambda r: r[2] - r[1])
        options = {e["id"] for e in wanted[stem]["entries"] if e["kind"] == "choice"}
        lines = []
        for n, row in enumerate(rows):
            kind = "m" if row[0][0] in options else "c"
            shot = int(n % a.every == a.every // 2 or row is widest or kind == "m")
            lines.append(f"{numbers[stem, row[0][0]]:x} {row[1]:x} {row[2]:x} {kind} {shot}\n")
        # the strings of one command (the options of a choice) are drawn together
        ids = {f"{numbers[stem, r[0][0]]:x}": r[0] for r in rows}
        shown, last, early = [], "", []
        while lines:                                # a line may leave the script stuck: go on with the next one from a new start
            part = run / f"run{len(rows) - len(lines)}"
            part.mkdir(exist_ok=True)
            (part / "items.txt").write_text("".join(lines), encoding="utf-8", newline="\n")
            r = subprocess.run([*EMU, a.iso, "--out", part, "--state-in", menu / "menu.p2s", "--script", "tools/debug/walk.lua",
                                "--var", f"ITEMS=[[{(part / 'items.txt').as_posix()}]]", "--var", f"PATHNAME='out/{name}'",
                                "--var", f"HOLD='{hold:x}'", *early, "--frames", str(3000 + 200 * len(lines)), "--timeout", "3000"],
                               cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
            text = (part / "log.txt").read_text(encoding="utf-8", errors="replace") if (part / "log.txt").exists() else ""
            got = [s for s in text.splitlines() if s.startswith(("TEXT ", "STUCK "))]
            shown += [s[5:] for s in got if s.startswith("TEXT ")]
            if "WALKED" in text:
                break
            if not got:                             # not even the first line
                last = (text.splitlines() or [r.stderr[-200:]])[-1]
                if not early:
                    early = ["--var", "EARLY=1"]
                    continue
                lines = lines[1:]
                if len(lines) < len(rows) - 1:
                    break
                continue
            at = next(k for k, s in enumerate(lines) if s.split()[0] == got[-1].split()[1])
            # stuck behind another line, such as a choice still open: try it once more, first after a new start
            lines = lines[at if at and got[-1].startswith("STUCK ") and got[-1].replace("STUCK", "TEXT") not in got else at + 1:]
        (run / "log.txt").write_text("".join(f"TEXT {numbers[stem, i]:x}\n" for n in shown for i in ids[n]),
                                     encoding="utf-8", newline="\n")
        if missing := [ids[f"{numbers[stem, r[0][0]]:x}"][0] for r in rows if f"{numbers[stem, r[0][0]]:x}" not in set(shown)]:
            return f"{stem}: {len(missing)} of {len(rows)} not shown: {' '.join(missing[:8])} {last}"
        (run / "ok").write_text(stamp)
        return None

    failed = 0
    todo = a.stems or list(wanted)
    with ThreadPoolExecutor(a.jobs) as pool:
        for problem in pool.map(walk, todo):
            if problem:
                failed += 1
                print(problem, flush=True)
    print(f"{len(todo)} scripts, {failed} not walked to the end")
    return bool(failed)


if __name__ == "__main__":
    sys.exit(main())
