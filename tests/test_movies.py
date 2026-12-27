import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import findings
import gfx_staffroll
import movies


def test_a_movie_with_a_script_is_left_to_that_script(monkeypatch, tmp_path):
    """make once wrote the Japanese staff roll and stamped it as up to date."""
    ran = []
    monkeypatch.setattr(movies, "OUT", tmp_path)
    monkeypatch.setattr(movies, "recipes", lambda: {"staffroll": {"script": "gfx_staffroll", "text": []}})
    monkeypatch.setattr(gfx_staffroll, "main", lambda: ran.append(1))
    movies.make([])
    assert ran and not list(tmp_path.iterdir())


def test_a_finding_is_its_leading_ids_under_a_severity():
    report = "\n".join(["`exe:0000aa` before any heading", "### Important", "| `s0101:0000ab`, `s0101:0000ac` | like `s0101:0000ff` |",
                        "no id here, `s0101:0000fe`", "**Minor**", "- prm/sysitm:0000ad: a noun stack"])
    assert findings.parse(report) == [("important", "s0101:0000ab", 3), ("important", "s0101:0000ac", 3), ("minor", "prm/sysitm:0000ad", 6)]
