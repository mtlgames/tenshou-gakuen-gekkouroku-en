"""English text in the movies (MOVIE.BIN), from the recipes in gfx/movies/*.json ("styles" are per file).

    python -X utf8 tools/arc.py x work/movie . movie      the disc's movies, needed first
    python -X utf8 tools/movies.py still NAME FRAME...   work/gfx/movies/NAME.png: those frames, Japanese | English
    python -X utf8 tools/movies.py make [NAME...]        work/gfx/movies/NAME.pss (only when the recipe changed)
    python -X utf8 tools/movies.py check                 every movie has a recipe or a reason to keep it; self-test

NAME is the file without .pss, such as sojin01. A recipe is {"keep": reason}, {"same": NAME} (the same file on the disc),
{"script": MODULE} (tools/MODULE.py draws it: its main() writes the .pss and the .sha1) or
    "still"  a frame before the fade to white at the end of a skill movie: the text joins that fade
    "slow"   [A, C]: the picture from frame A on is made of the frames A to C alone, ever slower, up to "still" and its fade:
             for lettering that flies over the whole picture. Needs "still"; "erase" is not used
    "pan"    {"base": F, "above": N, "rows": [[F, top, bottom], ...], "free": Y, "from": F, "full": F}: the same where no frame is
             clean: frame base with those rows of other frames (matched by the art above row Y) and N rows more on top, as a slow pan
    "plate"  {"base": F, "from": F, "full": F, ...}: the same where the art moves behind the lettering: from "from" (the last frame
             before the lettering) the picture turns into one still picture, by "full", that shrinks slowly until "still":
             frame base without its "holes" ([{"box", "ink", "near", "grow"}], as in "erase"), filled from the "layers"
             [{"at": F, "box", "match": the box whose art is lined up (without it: the layer's own place), and the ink that is
             lettering there too, "blend": true to take over the light around the hole}], first one first; what no layer has is made up from its surroundings.
             "thin": {"at": F, "share": .9, "box"}: base is that much of itself over frame F (someone who fades in).
             "flash": F, "at": [x, y]: a flash of light there from that frame
    "erase"  [{"box": [x, y, w, h], "from": F, "to": F, "at": F (the frame that shows the letters), "ink": [[r, g, b], ...],
             "near": 60, "grow": 3}]: fills in the pixels of those colours; without "ink" the whole box.
             "at": "each" looks for the colours in every frame anew (letters that move; mind what else has those colours).
             "ground": F takes them from that frame instead (a ground that stands still); "fill": [r, g, b] paints them
    "text"   [{"from": F, "full": F, "to": F, "gone": F, and the text options of tools/gfx.py}]: fades in and out
    "shows"  the title of a skill movie that the original already has in Latin letters (check holds titles against the skill menu)
Frames count from 0. Colours and boxes are those of the 640x448 picture (shown at 4:3)."""
import hashlib
import importlib
import inspect
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

import gfx
import pss

ROOT = Path(__file__).resolve().parents[1]
RECIPES, OUT = ROOT / "gfx/movies", ROOT / "work/gfx/movies"
W, H = pss.W, pss.H
SIZE = W * H * 3 // 2


def decode(name, out, only=None):
    """name's pictures as a file of yuv420p frames (only: the first and last wanted)."""
    pick = ["-vf", f"select=between(n\\,{only[0]}\\,{only[1]})"] if only else []
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "mpeg", "-i", str(pss.MOVIES / f"{name}.pss"), *pick,
                    "-f", "rawvideo", "-pix_fmt", "yuv420p", "-fps_mode", "passthrough", str(out)], check=True)


def rgb(frame):
    return cv2.cvtColor(np.asarray(frame).reshape(H * 3 // 2, W), cv2.COLOR_YUV2RGB_I420)


@lru_cache(None)
def letters(text):
    return np.asarray(gfx.lettering(json.loads(text)), np.float32)


def mask(shown, step):
    x, y, w, h = step["box"]
    if step.get("at") == "each":
        return None
    return gfx.ink_mask(shown[step.get("at", step["from"])][y:y + h, x:x + w], {"grow": 3, **step})


def ramp(n, a, b):
    return float(n >= b) if a == b else min(1, max(0, (n - a + 1) / (b - a + 1)))


LAST = 1 << 30


def slowed(n, recipe, shown):
    """Picture n of a movie whose clean frames "slow" run on, ever slower, until the fade."""
    a, c = recipe["slow"]
    half, x = (c - a) / 2, n - a
    at = a + half * (1 - np.exp(-x / half)) + half * x / (recipe["still"] - a)  # full speed at first
    k = min(int(at), c - 1)
    return cv2.addWeighted(shown[k], k + 1 - at, shown[k + 1], at - k, 0)


def joined(shown, pan):
    """The picture of frame pan["base"] with rows of other frames, matched to it by the art above the lettering, and
    pan["above"] rows more at the top."""
    up, find = pan["above"], cv2.SIFT_create()
    seen = np.zeros((H, W), np.uint8)
    seen[:pan["free"]] = 255
    points = {f: find.detectAndCompute(cv2.cvtColor(shown[f], cv2.COLOR_RGB2GRAY), seen) for f in {pan["base"], *(p[0] for p in pan["rows"])}}
    out = np.zeros((H + up, W, 3), np.float32)
    out[up:] = shown[pan["base"]]
    for f, top, bottom in pan["rows"]:
        (at, a), (to, b) = points[f], points[pan["base"]]
        pairs = [m for m, n in cv2.BFMatcher().knnMatch(a, b, 2) if m.distance < .7 * n.distance]
        move, _ = cv2.estimateAffinePartial2D(np.float32([at[m.queryIdx].pt for m in pairs]), np.float32([to[m.trainIdx].pt for m in pairs]))
        move[1, 2] += up
        there = cv2.warpAffine(shown[f], move, (W, H + up), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE).astype(np.float32)
        y = np.arange(H + up) - up
        share = np.clip(np.minimum(y - top, bottom - y) / 8, 0, 1)[:, None, None]  # soft edges, 8 rows
        out = out * (1 - share) + there * share
    return np.clip(out + .5, 0, 255).astype(np.uint8)


def panned(n, recipe, shown):
    """Picture n of a movie redrawn as a slow pan up over joined(), faded in from white."""
    pan = recipe["pan"]
    x = min(1, (n - pan["from"]) / (recipe["still"] - pan["from"]))
    down = pan["above"] * x * (2 - x)
    picture = cv2.warpAffine(shown["joined"], np.float32([[1, 0, 0], [0, 1, -down]]), (W, H))
    return cv2.addWeighted(picture, a := ramp(n, pan["from"], pan["full"]), picture, 0, 255 * (1 - a))


def lined_up(picture, on, box):
    """picture moved so that its art in box lies where on has it."""
    find, (x, y, w, h) = cv2.SIFT_create(), box
    seen = np.zeros((H, W), np.uint8)
    seen[y:y + h, x:x + w] = 255
    (at, a), (to, b) = (find.detectAndCompute(cv2.cvtColor(p, cv2.COLOR_RGB2GRAY), seen) for p in (picture, on))
    pairs = [m for m, n in cv2.BFMatcher().knnMatch(a, b, 2) if m.distance < .7 * n.distance]
    move, fit = cv2.estimateAffinePartial2D(np.float32([at[m.queryIdx].pt for m in pairs]), np.float32([to[m.trainIdx].pt for m in pairs]))
    if move is None or fit.sum() < 12:
        raise ValueError(f"the art in {box} has too little in common")
    return cv2.warpAffine(picture, move, (W, H), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)


def plated(shown, plate):
    """The still picture of "plate"."""
    out = shown[plate["base"]].astype(np.float32)
    if thin := plate.get("thin"):
        x, y, w, h = thin["box"]
        under = lined_up(shown[thin["at"]], shown[plate["base"]], thin.get("match", [0, 0, W, H])).astype(np.float32)
        out[y:y + h, x:x + w] = ((out - under * (1 - thin["share"])) / thin["share"])[y:y + h, x:x + w]
        out = np.clip(out, 0, 255)
    hole = np.zeros((H, W), np.uint8)

    def inked(picture, step):
        x, y, w, h = step["box"]
        m = np.zeros((H, W), np.uint8)
        m[y:y + h, x:x + w] = gfx.ink_mask(picture[y:y + h, x:x + w], {"grow": 3, **step})
        return m
    for step in plate.get("holes", []):
        hole |= inked(shown[plate["base"]], step)
    for step in plate.get("layers", []):
        x, y, w, h = step["box"]
        there = shown[step["at"]]
        if "match" in step:
            there = lined_up(there, shown[plate["base"]], step["match"])
        use = np.zeros((H, W), np.uint8)
        use[y:y + h, x:x + w] = 1
        use &= hole & (1 - inked(there, step) if "ink" in step else 1)
        if step.get("blend"):                                   # in the light of its new surroundings
            x, y, w, h = cv2.boundingRect(use)
            out = cv2.seamlessClone(there, out.astype(np.uint8), use * 255, (x + w // 2, y + h // 2), cv2.NORMAL_CLONE).astype(np.float32)
        else:
            share = cv2.GaussianBlur(cv2.dilate(use, np.ones((5, 5), np.uint8)).astype(np.float32), (0, 0), 2)[:, :, None]  # soft edges
            out = out * (1 - share) + there * share
        hole &= 1 - use
    out = np.clip(out + .5, 0, 255).astype(np.uint8)
    if not hole.any():
        return out
    made = cv2.inpaint(out, hole, 5, cv2.INPAINT_TELEA)
    share = cv2.GaussianBlur(hole.astype(np.float32), (0, 0), 3)[:, :, None]         # soft, as if in the lettering's glow
    return np.clip(made * (1 - share) + cv2.GaussianBlur(made, (0, 0), 9) * share + .5, 0, 255).astype(np.uint8)


def stilled(n, recipe, shown):
    """Picture n of a movie redrawn as the still picture of "plate"."""
    plate = recipe["plate"]
    big = 1.03 - .03 * (n - plate["from"]) / (recipe["still"] - plate["from"])
    picture = cv2.warpAffine(shown["plate"], cv2.getRotationMatrix2D((W / 2, H / 2), 0, big), (W, H), flags=cv2.INTER_CUBIC)
    a = ramp(n, plate["from"] + 1, plate["full"])
    picture = cv2.addWeighted(picture, a, shown[plate["from"]], 1 - a, 0)
    if n >= plate["flash"]:
        (x, y), light = plate["at"], np.exp((plate["flash"] - n) / 5)
        yy, xx = np.mgrid[:H, :W]
        light = light * np.exp(-((xx - x) / 220) ** 2 - ((yy - y) / 120) ** 2)[:, :, None]
        picture = np.clip(picture + (255 - picture.astype(np.float32)) * light + .5, 0, 255).astype(np.uint8)
    return picture


def faded(old, picture, white, was):
    """picture blurred and whitened as the movie's last picture `was` is in its frame `old`."""
    def fade(p, blur):
        return cv2.GaussianBlur(p, (0, 0), blur) * (1 - white) + 255 * white if blur else p * (1 - white) + 255 * white
    small, goal = (cv2.resize(p, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32) for p in (was, old))
    blur = min((0, .5, 1, 1.5, 2, 2.5, 3, 4, 5, 6), key=lambda b: np.abs(fade(small, b) - goal).mean())
    return np.clip(fade(picture.astype(np.float32), 4 * blur) + .5, 0, 255).astype(np.uint8)


def write(new, n, recipe, white=0):
    """Puts the recipe's text into the picture new of frame n."""
    for t in recipe.get("text", []):
        gone = t.get("gone", t.get("to", LAST))
        a = ramp(n, t["from"], t.get("full", t["from"])) * (1 - ramp(n, t.get("to", gone) + 1, gone) if n > t.get("to", gone) else 1)
        if n < t["from"] or n > gone or a <= 0:
            continue
        x, y, w, h = t["box"]
        ink = letters(json.dumps({k: v for k, v in t.items() if k not in ("from", "full", "to", "gone")}))
        area = new[y:y + h, x:x + w].astype(np.float32)
        color = ink[:, :, :3] + (255 - ink[:, :, :3]) * white
        cover = ink[:, :, 3:] / 255 * a
        new[y:y + h, x:x + w] = np.clip(area + (color - area) * cover + .5, 0, 255).astype(np.uint8)


def edit(frame, n, recipe, masks, shown):
    """The new yuv420p frame number n, or None where the recipe changes nothing."""
    old = rgb(frame)
    new, white = old.copy(), 0
    if (still := recipe.get("still")) is not None and n > still:
        dark, was = (np.percentile(f.max(2), 1) for f in (old, shown[still]))
        white = max(0, (dark - was) / (255 - was))
    if how := next((k for k in ("slow", "pan", "plate") if k in recipe), None):
        redrawn = {"slow": slowed, "pan": panned, "plate": stilled}[how]
        first = recipe["slow"][0] if how == "slow" else recipe[how]["from"]
        if n <= first:
            return None
        new = redrawn(min(n, still), recipe, shown)
        write(new, min(n, still), recipe)
        if n > still:
            new = faded(old, new, white, shown[still])
        return cv2.cvtColor(new, cv2.COLOR_RGB2YUV_I420).reshape(-1)
    for step, m in zip(recipe.get("erase", []), masks):
        if step["from"] <= n <= step.get("to", LAST):
            x, y, w, h = step["box"]
            if step.get("at") == "each":
                m = gfx.ink_mask(old[y:y + h, x:x + w], {"grow": 3, **step})
            if "ground" in step:
                new[y:y + h, x:x + w][m > 0] = shown[step["ground"]][y:y + h, x:x + w][m > 0]
            elif "fill" in step:
                new[y:y + h, x:x + w][m > 0] = [round(c + (255 - c) * white) for c in step["fill"]]
            else:
                b = 8                                       # the filling looks at the pixels round the box too
                x0, y0, x1, y1 = max(0, x - b), max(0, y - b), min(W, x + w + b), min(H, y + h + b)
                whole = np.zeros((H, W), np.uint8)
                whole[y:y + h, x:x + w] = m
                new[y0:y1, x0:x1] = cv2.inpaint(new[y0:y1, x0:x1], whole[y0:y1, x0:x1], 4, cv2.INPAINT_TELEA)
    write(new, n, recipe, white)
    if (new == old).all():
        return None
    changed = cv2.dilate((new != old).any(2).astype(np.uint8), np.ones((3, 3), np.uint8))
    out, made = np.array(frame).reshape(H * 3 // 2, W), cv2.cvtColor(new, cv2.COLOR_RGB2YUV_I420)
    out[:H][changed > 0] = made[:H][changed > 0]
    small = changed.reshape(H // 2, 2, W // 2, 2).max((1, 3)).reshape(-1)
    for k in range(2):
        plane, fresh = (p[H + k * H // 4:H + (k + 1) * H // 4].reshape(-1) for p in (out, made))
        plane[small > 0] = fresh[small > 0]
    return out.reshape(-1)


def recipes():
    out = {}
    for path in sorted(RECIPES.glob("*.json")):
        found = json.loads(path.read_text("utf-8"))
        styles = found.pop("styles", {})
        for r in found.values():
            r["text"] = [{**gfx.DEFAULT, **(styles[t["style"]] if "style" in t else {}), **{k: v for k, v in t.items() if k != "style"}}
                         for t in r.get("text", [])]
        out |= found
    return out


def frames_of(recipe):
    """The frames whose picture the recipe reads besides the one it changes."""
    want = {recipe["still"]} if "still" in recipe else set()
    for s in recipe.get("erase", []):
        want |= ({s.get("at", s["from"])} - {"each"}) | ({s["ground"]} if "ground" in s else set())
    if "slow" in recipe:
        want |= set(range(recipe["slow"][0], recipe["slow"][1] + 1))
    if "pan" in recipe:
        want |= {recipe["pan"]["base"], *(p[0] for p in recipe["pan"]["rows"])}
    if plate := recipe.get("plate"):
        want |= {plate["base"], plate["from"], *(s["at"] for s in plate.get("layers", [])), *([plate["thin"]["at"]] if "thin" in plate else [])}
    return want


def ready(name, recipe):
    """({frame: picture}, masks) for edit."""
    shown, want = {}, frames_of(recipe)
    with tempfile.TemporaryDirectory() as tmp:
        if want:
            decode(name, Path(tmp) / "f", (min(want), max(want)))
            raw = np.fromfile(Path(tmp) / "f", np.uint8).reshape(-1, SIZE)
            shown = {f: rgb(raw[f - min(want)]) for f in want}
    if "pan" in recipe:
        shown["joined"] = joined(shown, recipe["pan"])
    if "plate" in recipe:
        shown["plate"] = plated(shown, recipe["plate"])
    return shown, [mask(shown, s) for s in recipe.get("erase", [])]


def still(name, numbers):
    recipe = recipes().get(name, {})
    shown, masks = ready(name, recipe)
    rows = []
    with tempfile.TemporaryDirectory() as tmp:
        for n in numbers:
            decode(name, Path(tmp) / "f", (n, n))
            f = np.fromfile(Path(tmp) / "f", np.uint8)
            new = edit(f, n, recipe, masks, shown)
            rows.append(np.hstack([rgb(f), rgb(f if new is None else new)]))
    path = OUT / f"{name}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.vstack(rows)).save(path)
    print(path, "frames", *numbers)


def part(job):
    path, lo, hi, recipe, masks, shown = job
    raw = np.memmap(path, np.uint8, "r+").reshape(-1, SIZE)
    changed = set()
    for n in range(lo, hi):
        if (new := edit(raw[n], n, recipe, masks, shown)) is not None:
            raw[n] = new
            changed.add(n)
    raw.flush()
    return changed


def stamp(name, recipe):
    drawing = "".join(inspect.getsource(f) for f in (gfx.glyphs, gfx.lettering, gfx.ink_mask))
    code = Path(__file__).read_bytes() + drawing.encode() + Path(pss.__file__).read_bytes()
    if "script" in recipe:
        code += (ROOT / f"tools/{recipe['script']}.py").read_bytes()
    return hashlib.sha1(json.dumps([name, recipe], sort_keys=True).encode() + code).hexdigest()


def make(names):
    all_ = recipes()
    with ProcessPoolExecutor(6) as pool:
        for name in names or all_:
            recipe = all_[name]
            out, note = OUT / f"{name}.pss", OUT / f"{name}.sha1"
            if "keep" in recipe or "same" in recipe or out.exists() and note.exists() and note.read_text() == stamp(name, recipe):
                continue
            if "script" in recipe:                          # drawn by a module of its own, which writes the stamp too
                importlib.import_module(recipe["script"]).main()
                continue
            out.parent.mkdir(parents=True, exist_ok=True)
            data =(pss.MOVIES / f"{name}.pss").read_bytes()
            shown, masks = ready(name, recipe)
            with tempfile.TemporaryDirectory() as tmp:
                raw = Path(tmp) / "raw"
                decode(name, raw)
                count = raw.stat().st_size // SIZE
                step = max(20, count // 24)
                jobs = [(str(raw), a, min(a + step, count), recipe, masks, shown) for a in range(0, count, step)]
                changed = set().union(*pool.map(part, jobs))
                if not changed:
                    raise ValueError(f"{name}: the recipe changes no frame")
                out.write_bytes(pss.replace(data, pss.encode(data, raw, changed)))
            note.write_text(stamp(name, recipe))
            print(f"{name}: {len(changed)} of {count} frames changed")


def movies():
    return sorted(p.stem for p in pss.MOVIES.glob("*.pss"))


def made():
    """{MOVIE.BIN entry name: bytes} of every movie with new pictures, for the build; makes those that aren't up to date."""
    make([])
    all_ = recipes()
    return {f"{name}.pss": (OUT / f"{r.get('same', name)}.pss").read_bytes() for name, r in all_.items()
            if "keep" not in all_[r.get("same", name)]}


def title_of(recipe):
    """The skill's name as the movie shows it: drawn by the recipe, or already Latin in the original ("shows")."""
    return recipe.get("shows") or " ".join(t["text"] for t in recipe.get("text", []) if t.get("style") in ("kind", "name", "tamagami"))


def check():
    all_, bad = recipes(), []
    bad += [f"{n}: no recipe" for n in movies() if n not in all_]
    for name, r in all_.items():
        if "same" in r and (pss.MOVIES / f"{name}.pss").read_bytes() != (pss.MOVIES / f"{r['same']}.pss").read_bytes():
            bad.append(f"{name}: not the same file as {r['same']}")
        for t in r["text"]:
            gfx.lettering(t)                                # raises when the text doesn't fit
    menu = {e["en"].casefold() for e in json.loads((ROOT / "script/prm/sysskl.json").read_text("utf-8"))["entries"]}
    for part in ("skills", "combos", "tamagami"):
        for name, r in json.loads((RECIPES / f"{part}.json").read_text("utf-8")).items():
            if name != "styles" and "same" not in r and (title := title_of(r)).casefold() not in menu:
                bad.append(f"{name}: its title, {title!r}, is no name of the skill menu")
    grey = np.full(SIZE, 128, np.uint8)
    step = {"box": [10, 10, 40, 20], "from": 3, "fill": [255, 0, 0]}
    rec, m = {"erase": [step]}, [np.ones((20, 40), np.uint8)]
    r, g, b = rgb(edit(grey, 3, rec, m, {}))[15, 15]
    assert edit(grey, 2, rec, m, {}) is None and r > 245 and g < 10 and b < 10
    print("\n".join(bad) or f"movies: OK, {len(all_)} recipes")
    return not bad


if __name__ == "__main__":
    what, args = sys.argv[1], sys.argv[2:]
    if what == "still":
        still(args[0], [int(a) for a in args[1:]])
    elif what == "make":
        make(args)
    else:
        sys.exit(not check())
