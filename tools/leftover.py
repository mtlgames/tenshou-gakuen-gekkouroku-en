"""Japanese left in the built disc: every file is parsed again as built, not as script/ says it should be.

    python -X utf8 tools/leftover.py          # after tools/build.py; exit 1 on a hit nothing explains

A string with kana or kanji is explained when tools/boxes_px.py keeps the same Japanese in that file (never shown, or a
lookup key). What the extractor leaves out, and why, is tests/test_extract.py's part."""
import re
import sys

import arc
import boxes_px
import build
import exe
import extract
import iso9660

JAPANESE = re.compile(r"[ぁ-ヺ一-鿿々]")


def left(layout, stem, old, new):
    """[(offset, text)] of the unexplained Japanese strings in a built file."""
    kept = {s.jp for s in layout(old)[0] if boxes_px.box(stem, extract.entry(s)) is None}
    return [(s.start, s.jp) for s in layout(new)[0] if JAPANESE.search(re.sub(r"\[[^\]]*\]", "", s.jp)) and s.jp not in kept]


def main():
    bad, files = [], 0
    with open(build.OUT, "rb") as f, open(arc.ISO, "rb") as original:
        where = {path: (lba, size) for path, lba, size, _ in iso9660.listing(f)}
        perm = arc.permutation(original)
        there = where["/OUT.BIN"][0]
        built = {e[0]: e for e in arc.entries(arc.header(f, there, perm))}
        for name, layout, stem, old in extract.sources():
            if stem == "exe":
                lba, size = where["/" + exe.NAME.upper()]
                f.seek(lba * 2048)
                new = f.read(size)[:len(old)]
            else:
                new = arc.read(f, there, built[name], perm)
            files += 1
            bad += [f"{stem} {at:06x}: {text}" for at, text in left(layout, stem, old, new)]
    print("\n".join(bad[:60]) or f"leftover Japanese: none in {files} files")
    if bad:
        print(f"{len(bad)} strings")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())
