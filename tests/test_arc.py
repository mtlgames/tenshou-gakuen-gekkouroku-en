"""The archive codec round-trips and describes each archive completely (docs/re/archive.md)."""
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import arc  # noqa: E402

pytestmark = pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")


@pytest.mark.parametrize("name,count", [("out", 8128), ("voice", 22249), ("movie", 85)])
def test_header(name, count):
    lba = arc.ARCHIVES[name]
    with open(arc.ISO, "rb") as f:
        perm = arc.permutation(f)
        head = arc.header(f, lba, perm)
        f.seek(lba * 2048)
        raw = f.read(len(head))
    assert arc.encrypt(head, perm) == raw
    found = arc.entries(head)
    assert len(found) == count
    end = len(head)  # data follows the header, gapless, in table order
    for _, offset, size, _ in found:
        assert offset == end
        end += -(-size // 2048) * 2048


@pytest.mark.parametrize(
    "name,entry,magic",
    [("out", "half.tm2", b"TIM2"), ("out", "scr/dat/s0805_01.dat", b"OBJ\0"), ("voice", "0101a0010yuz.vag", b"VAGp"),
     ("movie", "bumper.pss", b"\0\0\1\xba")],
)
def test_file(name, entry, magic):
    lba = arc.ARCHIVES[name]
    with open(arc.ISO, "rb") as f:
        perm = arc.permutation(f)
        found = next(e for e in arc.entries(arc.header(f, lba, perm)) if e[0] == entry)
        data = arc.read(f, lba, found, perm, whole=True)
        f.seek(lba * 2048 + found[1])
        raw = f.read(len(data))
    assert data.startswith(magic)
    assert arc.encrypt(data, perm, found[3]) == raw
