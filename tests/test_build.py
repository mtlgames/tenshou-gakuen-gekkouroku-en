"""Identity build: unpack and repack with no edits gives the original disc, byte for byte."""
import hashlib
import io
import shutil
import struct
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import build  # noqa: E402


def test_pack_moves_later_files_when_one_grows():
    perm = np.random.default_rng(1).permutation(512)
    head = struct.pack("<3I", 1, 44, 2) + struct.pack("<8I", 0, 2048, 1, 7, 2, 4096, 1, 9) + b"a\0b\0"
    a, b = b"A".ljust(2048, b"x"), b"B".ljust(2048, b"y")  # leftovers past the size, as on the disc
    plain = arc.encrypt(head.ljust(2048, b"\0"), perm) + arc.encrypt(a, perm, 7) + arc.encrypt(b, perm, 9)

    same = io.BytesIO()
    arc.pack(io.BytesIO(plain), same, perm)
    assert same.getvalue() == plain

    grown = io.BytesIO()
    arc.pack(io.BytesIO(plain), grown, perm, {"a": b"z" * 3000})
    found = arc.entries(arc.header(grown, 0, perm))
    assert [e[:3] for e in found] == [("a", 2048, 3000), ("b", 6144, 1)]
    assert [arc.read(grown, 0, e, perm) for e in found] == [b"z" * 3000, b"B"]
    with pytest.raises(AssertionError):
        arc.pack(io.BytesIO(plain), io.BytesIO(), perm, {"c": b""})


@pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")
def test_identity_build():
    work = ROOT / "build/test_identity"
    work.mkdir(parents=True, exist_ok=True)
    try:
        build.build(work, work / "out.iso", replace={name: {} for name in arc.ARCHIVES})
        with open(work / "out.iso", "rb") as f:
            got = hashlib.file_digest(f, "sha1").hexdigest()
        listing = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()
        assert got == next(line.split()[0].lower() for line in listing if line.strip() and not line.startswith("#"))
    finally:
        shutil.rmtree(work)
