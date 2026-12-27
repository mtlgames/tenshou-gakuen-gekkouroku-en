"""The one-command check (the pre-commit hook runs it): every test file in tests/, four at a time.
Only what failed is printed in full."""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(test):
    r = subprocess.run([sys.executable, "-X", "utf8", "-m", "pytest", "-q", test], cwd=ROOT, capture_output=True,
                       stdin=subprocess.DEVNULL, text=True, encoding="utf-8")  # stdin: as in gate.py
    lines = (r.stdout + r.stderr).strip().splitlines() or ["(no output)"]
    print(f"{test}: " + ("\n".join(lines) + f"\nexit {r.returncode}" if r.returncode else lines[-1]), flush=True)
    return r.returncode


tests = sorted(f.relative_to(ROOT).as_posix() for f in (ROOT / "tests").glob("test_*.py"))
assert tests, "no tests found"
with ThreadPoolExecutor(4) as pool:
    sys.exit(int(any(list(pool.map(run, tests)))))
