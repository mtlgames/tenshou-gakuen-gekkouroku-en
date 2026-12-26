"""Lines are labelled with the player's reply they answer."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import flow  # noqa: E402


@pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")
def test_labels():
    def label(scene, key):
        return flow.label(f"scenario/{scene}", key)
    assert [label("s0101b", k) for k in ("00001a", "00004d", "000194", "000516")] == [
        "", "after 好き。", "after 嫌い。", "reply to 00001a"]
    assert label("s0104", "000fb9") == "after love"
    assert label("s0106a", "000c8d") == ""  # the replies have joined again
