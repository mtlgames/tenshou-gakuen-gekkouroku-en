"""OUT.BIN / VOICE.BIN / MOVIE.BIN reader and sector codec (docs/re/archive.md). Needs numpy.

usage: python -X utf8 tools/arc.py list [out|voice|movie]   # sector, size, name of every entry
       python -X utf8 tools/arc.py x OUTDIR [NAME_RE]       # extract (decrypted) matching OUT.BIN entries
"""
import os
import re
import struct
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.path.join(ROOT, "rom", "Tenshou Gakuen Gekkouroku (Japan) (Asmik Tokudane Series).iso")
ELF_LBA, ELF_SIZE = 429, 950100
ARCHIVES = {"out": 1090, "voice": 314729, "movie": 1246496}
PERM_AT = 0x1CBD08 - 0xFF000  # 512 u32 in the executable
KEY = 0x494F28EA  # header sectors; a file's sectors use the 4th field of its entry


def permutation(f):
    f.seek(ELF_LBA * 2048 + PERM_AT)
    perm = np.frombuffer(f.read(2048), "<u4").astype(np.intp)
    assert np.array_equal(np.sort(perm), np.arange(512))
    return perm


def decrypt(data, perm, key=KEY):
    """Whole 2048-byte sectors."""
    words = np.frombuffer(data, "<u4").reshape(-1, 512)
    return (words[:, perm] ^ (np.uint32(key) + np.arange(512, dtype="<u4"))).astype("<u4").tobytes()


def encrypt(data, perm, key=KEY):
    words = np.frombuffer(data, "<u4").reshape(-1, 512) ^ (np.uint32(key) + np.arange(512, dtype="<u4"))
    out = np.empty_like(words)
    out[:, perm] = words
    return out.astype("<u4").tobytes()


def header(f, lba, perm):
    """The decrypted header: u32 sectors, u32 names offset, u32 count, count x (name, offset, size, key)."""
    f.seek(lba * 2048)
    first = f.read(2048)
    sectors = struct.unpack_from("<I", decrypt(first, perm))[0]
    return decrypt(first + f.read((sectors - 1) * 2048), perm)


def entries(head):
    """[(name, byte offset in the archive, size, key)] in table order, which is also data order."""
    _, names, count = struct.unpack_from("<3I", head)
    out = []
    for i in range(count):
        name, offset, size, key = struct.unpack_from("<4I", head, 12 + 16 * i)
        start = names + name
        out.append((head[start : head.index(b"\0", start)].decode("cp932"), offset, size, key))
    return out


def read(f, lba, entry, perm, whole=False):
    """The file, decrypted. whole keeps the last sector's bytes past the size (needed to rebuild it)."""
    f.seek(lba * 2048 + entry[1])
    data = decrypt(f.read((entry[2] + 2047) // 2048 * 2048), perm, entry[3])
    return data if whole else data[: entry[2]]


def pack(src, dst, perm, replace=None):
    """Rewrite the archive file src (as dumped from the disc) to dst. replace: {entry name: new bytes}.
    Order, names and keys stay; offsets and sizes follow the new lengths. No replace = the same bytes."""
    replace = replace or {}
    head = bytearray(header(src, 0, perm))
    found = entries(head)
    unknown = set(replace) - {e[0] for e in found}
    assert not unknown, f"not in the archive: {sorted(unknown)}"
    position = len(head)
    dst.seek(position)
    for i, entry in enumerate(found):
        if entry[0] in replace:
            data = replace[entry[0]]
            size = len(data)
            data += bytes(-size % 2048)
        else:
            size = entry[2]
            data = read(src, 0, entry, perm, whole=True)
        struct.pack_into("<2I", head, 16 + 16 * i, position, size)
        dst.write(encrypt(data, perm, entry[3]))
        position += len(data)
    last = found[-1]  # anything after the last file is kept as it is
    src.seek(last[1] + (last[2] + 2047) // 2048 * 2048)
    dst.write(src.read())
    dst.seek(0)
    dst.write(encrypt(bytes(head), perm))


def main(argv):
    with open(ISO, "rb") as f:
        named = argv[1:2] if argv[0] == "list" else argv[3:4]
        which = named[0] if named else "out"
        lba = ARCHIVES[which]
        perm = permutation(f)
        found = entries(header(f, lba, perm))
        if argv[0] == "list":
            for name, offset, size, _ in found:
                print(offset // 2048, size, name)
            return
        out, pattern = argv[1], argv[2] if len(argv) > 2 else ""
        for entry in found:
            if re.search(pattern, entry[0]):
                path = os.path.join(out, *entry[0].split("/"))
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, "wb") as g:
                    g.write(read(f, lba, entry, perm))


if __name__ == "__main__":
    main(sys.argv[1:])
