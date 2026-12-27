"""The gate of phase 7: the polish list, every test, the phase-6 check, the width gate, then a build that reads itself back
(only meant files changed), has every changed byte accounted for (tools/audit.py), holds no Japanese (tools/leftover.py)
and boots. About 4 GB in build/. The steps of one stage don't depend on each other and run at the same time.

usage: python -X utf8 tools/gate.py"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STAGES = [[["tools/check.py"], ["tools/batches.py", "check"], ["tools/width_gate.py"]],
          [["tools/build.py"]],
          [["tools/audit.py"], ["tools/leftover.py"], ["tools/smoke.py", "build/gekkouroku_en.iso"]]]


def run(step):
    # stdin: the harness starts us with an invalid handle, which a captured run would inherit and crash on
    r = subprocess.run([sys.executable, "-X", "utf8", *step], cwd=ROOT, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                       stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace")
    print(f"== {' '.join(step)}: exit {r.returncode}\n{r.stdout}", flush=True)
    return r.returncode


if __name__ == "__main__":
    if "- [ ]" in (ROOT / "docs/polish.md").read_text(encoding="utf-8"):
        sys.exit("docs/polish.md has open items")
    for stage in STAGES:
        with ThreadPoolExecutor() as pool:
            if any(list(pool.map(run, stage))):
                sys.exit(1)
