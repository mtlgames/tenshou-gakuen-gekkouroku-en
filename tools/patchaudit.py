"""The skill's patchaudit.py with xdelta3's decode window capped at 2 GiB (above it: "source file too short").

    python -X utf8 tools/patchaudit.py ORIG PATCH --built BUILT [...]   same arguments as the skill's
"""
import importlib.util
import os
import subprocess
import sys

from skill import SCRIPTS

sys.path.append(SCRIPTS)
spec = importlib.util.spec_from_file_location("skill_patchaudit", os.path.join(SCRIPTS, "patchaudit.py"))
audit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(audit)


def decode(exe, src, patch, out):
    size = min(max(os.path.getsize(src), 1 << 20), 1 << 31)
    r = subprocess.run([exe, "-f", "-d", "-n", *audit.ARMOR(exe), "-B", str(size), "-s", str(src), str(patch), str(out)],
                       capture_output=True, text=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        sys.exit(f"xdelta3 could not decode {patch}: {r.stderr.strip()[:300]}")


audit.xdelta_decode = decode

if __name__ == "__main__":
    sys.exit(audit.main())
