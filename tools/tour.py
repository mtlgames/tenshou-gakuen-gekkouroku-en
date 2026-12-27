"""The QA tour: redrawn pictures and movies shown by the game itself, menus and lines, as sheets for the visual review.

    python -X utf8 tools/tour.py pics ISO work/qa/tour_run/en     every redrawn .tm2 file and movie (tools/debug/pics.lua) -> OUT/pics/
    python -X utf8 tools/tour.py sheets                           work/qa/tour/<part>/*.png, the original's twins in work/qa/tour_jp/

Run `pics` for both discs (build/qa.iso -> en, build/original.iso -> jp), `tools/debug/boxes.sh ISO work/qa/tour_run/<en|jp>` for
the menus and `tools/debug/walk.py build/qa.iso` for the lines and (`--kind choice`) the choices first. build/qa.iso: a copy of the build, so that it can't
change under a run. Runs that are done for this very disc are kept."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import batches

ROOT = Path(__file__).resolve().parents[1]
RUNS, SHEETS = ROOT / "work/qa/tour_run", {"en": ROOT / "work/qa/tour", "jp": ROOT / "work/qa/tour_jp"}
LONG = {"opening": 60, "staffroll": 240}    # frames between two shots; the others: 15
SIZE = (1280, 1280)
CLOSE = {"bt/f001500.png": (140, 340, 310, 460), "eye/f000360.png": (0, 380, 340, 480)}    # small lettering of the menus
TINY = "help", "intro", "scripts", "battle_ui", "objects", "save"  # pictures with lettering too small for a reviewer at the game's own size


def pictures():
    """[(number, path, width, height, group)] of the redrawn pictures that are a file of their own."""
    rows = [r + [""] * 8 for r in batches.read_tsv(ROOT / "gfx/rows.tsv")[1:]]
    return [(r[0], r[1], int(r[4]), int(r[5]), r[6]) for r in rows if not r[7] and int(r[2], 0) == 0 and r[1].endswith(".tm2")]


def movies():
    return sorted(m for p in (ROOT / "gfx/movies").glob("*.json") for m in json.loads(p.read_text("utf-8")) if m != "styles")


def emulate(iso, out, *args):
    out.mkdir(parents=True, exist_ok=True)
    with open(out.with_suffix(".log"), "w", encoding="utf-8") as log:
        return subprocess.run([sys.executable, "-X", "utf8", "tools/skill.py", "emu.py", iso, "--out", out, "--timeout", "3000", *map(str, args)],
                              cwd=ROOT, stdin=subprocess.DEVNULL, stdout=log, stderr=log).returncode


def pics(iso, out):
    out = ROOT / out / "pics"
    stamp, menu = str((ROOT / iso).stat().st_mtime_ns), out / "menu"
    done = lambda run: (run / "ok").exists() and (run / "ok").read_text() == stamp  # noqa: E731
    if not done(menu):
        emulate(iso, menu, "--script", "tools/debug/warp.lua", "--var", "SCENE='titlemenu'", "--frames", 2900, "--state-out", menu / "menu.p2s")
        (menu / "ok").write_text(stamp)
    files, films = pictures(), movies()
    jobs = {f"p{n // 40}": [f"p {f[1]} p{f[0]}" for f in files[n:n + 40]] for n in range(0, len(files), 40)}
    short = [m for m in films if m not in LONG]
    jobs |= {f"m{n // 8}": [f"m {m}.pss {m}" for m in short[n:n + 8]] for n in range(0, len(short), 8)}
    jobs |= {m: [f"m {m}.pss {m}"] for m in films if m in LONG}

    def run(job):
        name, lines = job
        here = out / name
        if done(here):
            return ""
        here.mkdir(parents=True, exist_ok=True)
        for old in here.glob("*.png"):
            old.unlink()
        (here / "items.txt").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
        emulate(iso, here, "--state-in", menu / "menu.p2s", "--script", "tools/debug/pics.lua", "--var",
                f"ITEMS=[[{(here / 'items.txt').as_posix()}]]", "--var", f"EVERY={LONG.get(name, 15)}", "--frames", 33000)  # the staff roll takes 30366
        if f"SHOWN {len(lines)}" not in (here / "log.txt").read_text("utf-8", errors="replace"):
            return f"{name}: not all shown, see {here / 'log.txt'}"
        (here / "ok").write_text(stamp)
        return ""

    with ThreadPoolExecutor(8) as pool:
        bad = [b for b in pool.map(run, jobs.items()) if b]
    print("\n".join(bad) or f"{len(files)} pictures and {len(films)} movies shown")
    return bool(bad)


FONT = ImageFont.load_default(16)


def pack(cells, part, keep):
    """Sheets work/qa/tour/<part>/<name>.png of [(label, English, Japanese)]; pictures of one cell have one size."""
    sheets, x, y, row = [[]], 0, 0, 0
    for label, en, jp in cells:
        w, h = max(en.width, 9 * len(label)) + 8, en.height + 26
        if x + w > SIZE[0]:
            x, y, row = 0, y + row, 0
        if y + h > SIZE[1]:
            sheets.append([])
            x = y = row = 0
        sheets[-1].append((x, y, label, en, jp))
        x, row = x + w, max(row, h)
    for folder in SHEETS.values():      # an earlier run may have left more sheets than this one makes
        for old in (folder / part).glob(f"{keep}_[0-9]*.png"):
            if old.stem[len(keep) + 1:].isdigit():
                old.unlink()
    for n, sheet in enumerate(s for s in sheets if s):
        size = SIZE[0], max(y + en.height for _, y, _, en, _ in sheet) + 26
        for side, k in (("en", 3), ("jp", 4)):
            if sheet[0][k] is None:
                continue
            im = Image.new("RGB", size, (70, 40, 90))
            for cell in sheet:
                im.paste(cell[k], (cell[0], cell[1] + 22))
                ImageDraw.Draw(im).text((cell[0] + 2, cell[1] + 1), cell[2], (255, 255, 0), FONT)
            path = SHEETS[side] / part / f"{keep}_{n:02}.png"
            path.parent.mkdir(parents=True, exist_ok=True)
            im.save(path)


def shot(path):
    return Image.open(path).convert("RGB")


def small(im):
    return np.asarray(im.convert("L").resize((160, 120)), dtype=np.int16)


def picture_sheets():
    found = {s: {p.stem: p for p in (RUNS / s / "pics").glob("p*/p*.png")} for s in ("en", "jp")}
    groups = {}
    for number, _, w, h, group in sorted(pictures(), key=lambda r: (r[4], r[3], r[2])):
        box = (0, 0, min(640, w), min(480, round(h * 480 / 448) + 2))       # 448 lines of the game are 480 of the shot
        zoom = 2 if box[2] <= 320 and box[3] <= 240 or group in TINY else 1
        cut = [shot(found[s][f"p{number}"]).crop(box).resize((box[2] * zoom, box[3] * zoom), Image.LANCZOS) for s in ("en", "jp")]
        groups.setdefault(group, []).append((f"p{number}", *cut))
    for group, cells in groups.items():
        pack(cells, "pictures", group)


def movie_sheets():
    groups = {"movies": [], "staffroll": []}  # the names of the staff roll can only be read at the game's own size
    for name in movies():
        folder = {s: next((RUNS / s / "pics").glob(f"*/{name}_0010.png")).parent for s in ("en", "jp")}
        frames = [f for f in (p.name for p in sorted(folder["en"].glob(f"{name}_*.png"))) if (folder["jp"] / f).exists()]
        differ = [f for f in frames if np.abs(small(shot(folder["en"] / f)) - small(shot(folder["jp"] / f))).mean() > 1.5] or frames
        count = 24 if name in LONG else 6
        group, size = (name, (632, 474)) if name in groups else ("movies", (420, 315))
        for f in dict.fromkeys(differ[round(i)] for i in np.linspace(0, len(differ) - 1, count)):
            groups[group].append((f[:-4], *(shot(folder[s] / f).resize(size, Image.LANCZOS) for s in ("en", "jp"))))
    for group, cells in groups.items():
        pack(cells, "movies", group)


def menu_sheets():
    for run in sorted(p for p in (RUNS / "en").iterdir() if p.is_dir() and p.name != "pics"):
        kept, cells = [], []
        for path in sorted(run.glob("f*.png")):
            en = shot(path)
            s = small(en)
            if s.std() < 4 or any(np.abs(s - k).mean() < 2 for k in kept):      # empty, or seen before
                continue
            kept.append(s)
            twin = RUNS / "jp" / run.name / path.name
            cells.append((f"{run.name} {path.stem}", en.resize((632, 474), Image.LANCZOS),
                          shot(twin).resize((632, 474), Image.LANCZOS) if twin.exists() else Image.new("RGB", (632, 474))))
        pack(cells, "menus", run.name)
    pack([(f"{name[:-4]} enlarged", *(shot(RUNS / s / name).crop(box).resize(((box[2] - box[0]) * 3, (box[3] - box[1]) * 3), Image.LANCZOS)
                                      for s in ("en", "jp"))) for name, box in CLOSE.items()], "menus", "close")


def choice_sheets():
    """Every menu of choices (walk.py --out work/qa/choices --kind choice)."""
    cells = []
    for path in sorted((ROOT / "work/qa/choices").glob("*/run*/t*.png")):
        im = shot(path).crop((0, 100, 640, 480))
        cells.append((f"{path.parts[-3].removeprefix('scenario_')} {path.stem[1:]}", im.resize((420, 249), Image.LANCZOS), None))
    pack(cells, "choices", "choices")


def line_sheets():
    walk = ROOT / "work/qa/walk"
    choices = {f"{stem}:{e['id']}" for stem, _, doc in batches.load() for e in doc["entries"] if e["kind"] == "choice"}  # they have sheets
    numbers = (line.split("\t") for line in (walk / "strings.tsv").read_text(encoding="utf-8").splitlines())
    skip = {f"t{n}" for i, n in numbers if i in choices}
    cells, black = [], 0
    for path in sorted(walk.glob("*/run*/t*.png")):
        if path.stem in skip:
            continue
        im = shot(path).crop((0, 320, 640, 480))
        if small(im).max() < 60:  # a script that goes on from another's screen: started alone, it stays behind the title's fade-out
            black += 1
            continue
        cells.append((f"{path.parts[-3].removeprefix('scenario_')} {path.stem[1:]}", im.resize((632, 158)), None))
    print(f"{len(cells)} lines on the sheets; {black} shots are black: drawn, but not to be seen")
    pack(cells, "lines", "lines")


if __name__ == "__main__":
    if sys.argv[1:2] == ["pics"]:
        sys.exit(pics(*sys.argv[2:]))
    for part in sys.argv[2:] or ["picture", "movie", "menu", "line", "choice"]:
        globals()[f"{part}_sheets"]()
    print({p.name: len(list(p.glob("*.png"))) for p in sorted(SHEETS["en"].iterdir()) if p.is_dir()})
