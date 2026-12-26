"""Every shipped script parses completely and every relative jump lands on a command (docs/re/text.md)."""
import re
import sys
from pathlib import Path

import pytest

sys.path.append(str(Path(__file__).resolve().parents[1] / "tools"))
import arc  # noqa: E402
import scr  # noqa: E402

pytestmark = pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")
# Developer leftovers in old command layouts (docs/re/text.md).
BROKEN = re.compile(r"scr/dat/(adv_test|clear_test|iroiro_test|person|run_test|script_t\w+)\.dat")


def test_scripts_parse_and_jumps_land():
    lba = arc.ARCHIVES["out"]
    jumps = count = 0
    with open(arc.ISO, "rb") as f:
        perm = arc.permutation(f)
        for entry in arc.entries(arc.header(f, lba, perm)):
            if not entry[0].startswith("scr/dat/") or BROKEN.fullmatch(entry[0]):
                continue
            data = arc.read(f, lba, entry, perm)
            commands = scr.parse(data)
            count += 1
            starts = {c[0] for c in commands}
            size = int.from_bytes(data[4:8], "little")
            for offset, op, args in commands:
                fmt = scr.FORMATS[op]
                pos = offset + len(f"{op:x}".zfill(2)) // 2 if op < 0x100 else offset + (op.bit_length() + 7) // 8
                for kind, arg in zip(fmt, args):
                    pos += 2 + len(arg) if kind == "s" else scr._SIZE[kind]
                    if kind != "l":
                        continue
                    target = pos + (arg - 0x10000 if arg >= 0x8000 else arg)
                    while target < size and target not in starts and data[target] == 0:
                        target += 1
                    assert target == size or target in starts, (entry[0], hex(offset), hex(target))
                    jumps += 1
    assert count > 700 and jumps > 30000
