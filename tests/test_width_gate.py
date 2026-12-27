"""Every string has a box, the marker build's text fills it without tripping the lint, and the lint sees what is wrong."""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import arc  # noqa: E402
import batches  # noqa: E402
import boxes_px  # noqa: E402
import build  # noqa: E402
import marker  # noqa: E402
import tlform  # noqa: E402
import width_gate  # noqa: E402

pytestmark = pytest.mark.skipif(not Path(arc.ISO).exists(), reason="no dump in rom/")


def test_marker_text_fits_its_boxes():
    bad = []
    for stem, e in boxes_px.entries():
        if boxes_px.box(stem, e):
            bad += width_gate.problems(stem, {**e, "en": marker.marker(stem, e)})
    assert not bad, "\n".join(bad[:20])


@pytest.mark.parametrize("en, wrong", [
    ("Fine.[n]", ""), ("Fine.", "[n] at the end"), ("a[n]b[n]c[n]d[n]", "4 lines"),
    ("Far too wide for a single line of the message window of this game[n]", "pixels wide"), ("%s[n]", "%-codes"),
    ("[c:6001]Hi[n]", "not in the Japanese"), ("\n".join("i" * 64 for _ in range(3)).replace("\n", "[n]") + "[n]", "bytes")])
def test_lint(en, wrong):
    found = list(width_gate.problems("scenario/s0101", {"id": "000001", "kind": "dlg", "jp": "あ[n]", "en": en}))
    assert any(wrong in f for f in found) if wrong else not found


def test_a_marker_the_japanese_has_no_command_for_is_refused(monkeypatch):
    e = {"id": "000451", "kind": "dlg", "jp": "鍛えてもらうわ。[n]"}
    e["en"] = tlform.layout("I'll have {CALL} drill you.", "scenario/s1819", e)
    assert any("{CALL}" in f for f in width_gate.problems("scenario/s1819", e))
    monkeypatch.setattr(boxes_px, "entries", lambda: [("scenario/s1819", e)])
    with pytest.raises(ValueError, match="CALL"):
        build.script_texts()


def test_a_starred_term_binds_a_line_that_is_nothing_else():
    entries, terms = batches.index(), batches.glossary()
    assert any("Cheering" in p for p in batches.problems(entries["prm/sysskl:007735"], "Cheer", terms))
    assert not batches.problems(entries["prm/sysskl:007735"], "Cheering", terms)
    talk = {**entries["prm/sysskl:007735"], "jp": "応援するよ！"}
    assert not batches.problems(talk, "I'll root for you!", terms)


def test_the_category_of_a_tamagami_skill_is_condensed():
    e = {"id": "009ea3", "kind": "desc", "jp": "【魂・自】範囲内の敵味方が完全防御となる"}
    e["en"] = tlform.layout("Automatic Tamagami: Gives both sides in range a full guard", "prm/sysskl", e)
    assert not list(width_gate.problems("prm/sysskl", e))
    label = width_gate.font.condensed("Automatic Tamagami:")
    assert width_gate.fitted("prm/sysskl", e) == e["en"].replace("Automatic Tamagami:", label)
    ordinary = {**e, "en": "Automatic: Heals an ally"}
    assert width_gate.fitted("prm/sysskl", ordinary) == ordinary["en"]


def test_a_wide_name_is_stored_condensed():
    e = {"id": "000001", "kind": "name", "jp": "若林", "en": "Yuuzaki Ryou"}
    name = width_gate.fitted("scenario/s0101", e)
    assert width_gate.font.measure(e["en"]) > 120 >= width_gate.font.measure(name)
    assert width_gate.extract.encode(name)[:4] == b"\x85\x79\x85\x96"  # Y, u: 0x40 + code - 0x20, one more from 0x7F on
    assert width_gate.fitted("scenario/s0101", {**e, "en": "Ryou"}) == "Ryou"


def test_wraps_like_the_engine():
    assert width_gate.wrapped("one two three", 80) == ["one two", "three"]
