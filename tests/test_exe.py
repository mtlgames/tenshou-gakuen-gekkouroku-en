"""The patched executable: strings that outgrow their place move, and the code or table that used them follows."""
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import exe  # noqa: E402
import extract  # noqa: E402

pytestmark = pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")
CODE, TABLE, SHORT, STUCK = "0d8608", "0da458", "0df410", "0e3040"  # loaded by 0x114DC4; pointer at 0x1D95B8


def test_long_strings_move(tmp_path):
    data = extract.executable_bytes()
    long = "An English line that is a good deal longer than the Japanese it replaces %s"
    out = exe.build(data, {CODE: long, TABLE: long + "!", SHORT: "Yes[n]No"}, tmp_path)
    offset, _, start, size = struct.unpack_from("<4I", out, struct.unpack_from("<I", out, 0x1C)[0] + 0x24)
    assert start == exe.SEG and offset + size == len(out)

    def string(address):
        at = address - start + offset
        return out[at : out.index(b"\0", at)].decode()

    def word(address):
        return struct.unpack_from("<I", out, address - exe.BASE)[0]

    assert string(word(0x1D95B8)) == long + "!"
    load = word(0x114DC4)  # lw a0, slot(gp)
    assert load >> 21 == 0x23 << 5 | 28
    assert string(word(exe.GP + exe.signed(load))) == long
    at = int(SHORT, 16)
    assert out[at : at + 8] == b"Yes\nNo\0\0"


def test_a_string_code_copies_stays(tmp_path):
    with pytest.raises(ValueError, match="can't move"):
        exe.build(extract.executable_bytes(), {STUCK: "x" * 40}, tmp_path)
