"""TEMPORAL-01/02 section 24: bisect which earlier GL test file is needed for the test_sky01 access violation (test_temporal02 collected, deselected).
Runs pytest in a subprocess per trial; a trial 'crashes' if the process exits with a non-zero code and the log shows an
access violation. Writes each trial's log and a summary to renders/refinements/TEMPORAL-01/02/regression/bisect/.
Run from the project venv: python tools/temporal02_gl_bisect.py <repository root>"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(sys.argv[1])
OUT = ROOT / "renders/refinements/TEMPORAL-01/02/regression/bisect"
OUT.mkdir(parents=True, exist_ok=True)
PY = str(ROOT / ".venv/Scripts/python.exe")
files = sorted(p.name for p in (ROOT / "tests").glob("test_*.py") if p.name < "test_sky01.py")
env = dict(os.environ, COSMIC_TEST_OPENGL="1")
trials = []


def crashes(subset, tag):
    args = [PY, "-X", "faulthandler", "-m", "pytest", "-q", "-p", "no:cacheprovider", *[f"tests/{f}" for f in subset],
            "tests/test_sky01.py", "tests/test_temporal02.py", "--deselect", "tests/test_temporal02.py"]
    log = OUT / f"{tag}.log"
    with open(log, "w", encoding="utf-8") as fh:
        rc = subprocess.run(args, cwd=ROOT, env=env, stdout=fh, stderr=subprocess.STDOUT).returncode
    text = log.read_text(encoding="utf-8", errors="replace")
    crashed = rc != 0 and "access violation" in text
    trials.append({"tag": tag, "files": subset, "returncode": rc, "crashed": crashed, "last": text.strip().splitlines()[-1][:200] if text.strip() else ""})
    print(tag, len(subset), "files", "CRASH" if crashed else f"ok (rc {rc})", flush=True)
    (OUT / "bisect.json").write_text(json.dumps(trials, indent=1))
    return crashed


if not crashes(files, "all-before"):
    print("no crash with all earlier files and test_sky01 only: the later files or the full collection matter")
    sys.exit(0)
if crashes([], "none-before"):
    print("crashes with no earlier files: test_sky01 alone (plus test_temporal02 collected)")
    sys.exit(0)
# Find a minimal prefix-free culprit: halve the candidate list while the crash persists.
cand, step = files, 0
while len(cand) > 1:
    step += 1
    half = cand[: len(cand) // 2]
    if crashes(half, f"step{step}-first-half"):
        cand = half
    elif crashes(cand[len(cand) // 2:], f"step{step}-second-half"):
        cand = cand[len(cand) // 2:]
    else:
        print("the crash needs files from both halves:", cand)
        break
print("culprit candidates:", cand)
