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


def test_a_changed_line_is_not_settled_by_the_change(monkeypatch, tmp_path):
    """"HP" became "all HP" in 00cf8b for another reason; the finding was about "HP"."""
    folder = tmp_path / "review"
    folder.mkdir()
    (folder / "b1.md").write_text("### Important\n- `exe:0000aa`: HP is an abbreviation\n### Minor\n- `exe:0000ab`: stiff\n", encoding="utf-8")
    old = batches.digest("Restores 25% of HP")
    (folder / "b1.pairs.hashes").write_text(f"exe:0000aa\t{old}\nexe:0000ab\t{old}\n", encoding="utf-8")
    monkeypatch.setattr(batches, "TL", tmp_path)
    monkeypatch.setattr(findings, "SETTLED", tmp_path / "settled.tsv")
    monkeypatch.setattr(findings, "reasons", dict)
    entries = {i: {"en": "Restores 25% of all HP"} for i in ("exe:0000aa", "exe:0000ab")}
    still = [("important", "exe:0000aa", "b1.md:2")]
    assert findings.unsettled(entries) == still
    findings.SETTLED.write_text(f"id\tdigest\twhy\nexe:0000aa\t{batches.digest('Restores 25% of all HP')}\tanswered\n", encoding="utf-8")
    assert findings.unsettled(entries) == []
    entries["exe:0000aa"] = {"en": "Restores 25% of the HP"}    # changed after the second look
    assert findings.unsettled(entries) == still
    monkeypatch.setattr(findings, "reasons", lambda: {("important", "exe:0000aa"): "HP is the label on the bars"})
    assert findings.unsettled(entries) == []
