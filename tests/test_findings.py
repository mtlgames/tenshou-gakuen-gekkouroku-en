import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import batches
import findings

# lines of work/tl/review/b005+b006+b007.md, which was once read as a report without findings
SHORT = """### Issues

Reviewed all **491 entries** through `## END - 491 entries`. All IDs below carry the prefix `prm/sysskl:`.

#### Critical

None confirmed.

#### Important

| ID | JP gist | Problem | Suggested EN |
|---|---|---|---|
| `00777f` | 邪を祓い鎮め、封じる木刀 | Drops the wooden sword distinction. | Wooden sword |
| `007d48`, `007d73` | 周囲の敵を蹴り飛ばす物理攻撃 | Compare `008c32`. | Physical kicks |

- `007a86`, `007aa9` — 【魂・コ】／【魂・自】 identifies both.

#### Minor

| `0072bc` | 五爪の龍笛 | “5-Claw” reads like inventory shorthand. | Five-Clawed Dragon Flute |

**Assessment: Needs fixes**
"""


def test_a_prefix_declared_once_counts_for_every_short_id():
    found = findings.parse(SHORT)
    assert [(level, i.removeprefix("prm/sysskl:")) for level, i, _ in found] == [
        ("important", "00777f"), ("important", "007d48"), ("important", "007d73"), ("important", "007a86"),
        ("important", "007aa9"), ("minor", "0072bc")]
    assert all(i.startswith("prm/sysskl:") for _, i, _ in found)


def test_a_report_that_cannot_be_read_is_an_error():
    known = {i: {} for _, i, _ in findings.parse(SHORT)}
    assert findings.unreadable(SHORT, known) == []
    assert findings.unreadable(SHORT.replace("prefix `prm/sysskl:`", "usual prefix"), known)     # short ids of nothing
    assert findings.unreadable("### Important\n\nThe third line is wrong.\n\nAssessment: Needs fixes", known)    # no id at all
    assert findings.unreadable("### Important\n- `s0406c:000057d`: a digit too many", {"s0406c:00057d": {}})


def test_a_changed_line_with_two_findings_still_needs_its_row(monkeypatch, tmp_path):
    """The prose of 00a131 changed, but not the label that the second finding was about."""
    folder = tmp_path / "review"
    folder.mkdir()
    (folder / "b1.md").write_text("### Important\n- `exe:0000aa`: the prose\n- `exe:0000aa`: the label\n- `exe:0000ab`: once\n", encoding="utf-8")
    (folder / "b1.pairs.hashes").write_text("exe:0000aa\told\nexe:0000ab\told\n", encoding="utf-8")
    monkeypatch.setattr(batches, "TL", tmp_path)
    monkeypatch.setattr(findings, "reasons", dict)
    entries = {"exe:0000aa": {"en": "new"}, "exe:0000ab": {"en": "new"}}
    assert findings.unsettled(entries) == [("important", "exe:0000aa", "b1.md:2"), ("important", "exe:0000aa", "b1.md:3")]
    monkeypatch.setattr(findings, "reasons", lambda: {("important", "exe:0000aa"): "both answered"})
    assert findings.unsettled(entries) == []
