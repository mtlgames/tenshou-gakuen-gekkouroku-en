"""Save editor for a game-written card (docs/re/debug.md §Save data). Slot 1 only.

    python -X utf8 tools/debug/save.py IN.ps2 OUT.ps2 [--money N] [--family 名] [--given 名] [--nick 名]
"""
import argparse
import struct

from mc import Card

FILE = "BISLPM-66566/BISLPM-66566"
BLOCK = 0xC00  # slot 1 game block
MONEY = (0x40, BLOCK + 0x6C0)  # slot-list copy, loaded value
NAMES = {"family": (BLOCK + 0x18, 8), "given": (BLOCK + 0x20, 8), "nick": (BLOCK + 0x28, 12)}  # offset, bytes


def edit(data, money=None, **names):
    data = bytearray(data)
    if struct.unpack_from("<I", data, MONEY[0])[0] != struct.unpack_from("<I", data, MONEY[1])[0]:
        raise ValueError("slot 1 is empty or the layout is not what this editor expects")
    if money is not None:
        for off in MONEY:
            struct.pack_into("<I", data, off, money)
    for key, text in names.items():
        if text is None:
            continue
        off, size = NAMES[key]
        raw = text.encode("cp932")
        if len(raw) >= size:
            raise ValueError(f"--{key}: at most {(size - 1) // 2} full-width characters")
        data[off:off + size] = raw.ljust(size, b"\0")
    if names.get("family") or names.get("given"):  # the slot list shows "family　given"
        full = b"\x81\x40".join(bytes(data[NAMES[k][0]:NAMES[k][0] + 8]).split(b"\0")[0] for k in ("family", "given"))
        data[0x11:0x20] = full[:14].ljust(15, b"\0")
    return bytes(data)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("card")
    ap.add_argument("out")
    ap.add_argument("--money", type=int)
    for key in NAMES:
        ap.add_argument(f"--{key}")
    a = ap.parse_args(argv)
    card = Card(a.card)
    card.write(FILE, edit(card.read(FILE), a.money, **{k: getattr(a, k) for k in NAMES}))
    card.save(a.out)


if __name__ == "__main__":
    main()
