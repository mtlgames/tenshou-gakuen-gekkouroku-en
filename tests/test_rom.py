"""The dump is the disc the notes describe (fast: the full SHA-1 is tools/check_rom.py's job)."""
from pathlib import Path

import pytest

ISO = Path(__file__).resolve().parents[1] / "rom/Tenshou Gakuen Gekkouroku (Japan) (Asmik Tokudane Series).iso"


@pytest.mark.skipif(not ISO.exists(), reason="no dump in rom/")
def test_dump_is_slpm_66906():
    assert ISO.stat().st_size == 3407872000
    with ISO.open("rb") as f:
        f.seek(292 * 2048)
        assert b"SLPM_669.06" in f.read(57)
        f.seek(429 * 2048)
        assert f.read(4) == b"\x7fELF"
