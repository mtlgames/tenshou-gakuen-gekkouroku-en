"""tools/debug/save.py on a synthetic save file (no card, no disc needed)."""
import struct
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools/debug"))
import save  # noqa: E402


def test_edit():
    data = bytearray(0x1400)
    for off in save.MONEY:
        struct.pack_into("<I", data, off, 5000)
    out = save.edit(bytes(data), money=123, family="草", given="八", nick="や")
    assert len(out) == len(data)
    assert [struct.unpack_from("<I", out, off)[0] for off in save.MONEY] == [123, 123]
    assert out[0x11:0x17] == "草　八".encode("cp932")
    for bad in (lambda: save.edit(bytes(data), family="鬱鬱鬱鬱"),):
        try:
            bad()
        except ValueError:
            pass
        else:
            raise AssertionError("a name that leaves no NUL must be refused")
