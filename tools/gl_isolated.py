"""Process-isolated GL test runner (TEMPORAL-01/03 section 6): every test file in its own fresh Python process, sequentially.

A safeguard and diagnostic, not evidence that a native defect is fixed: a file that crashes only alongside others passes
here. Nothing is skipped or deselected; each file's exit status (including native crashes, reported as negative or as
Windows exception codes such as 0xC0000005), its pytest summary line and its duration are recorded.
Output: OUT/isolated.json and OUT/<file>.log.
Run from the project venv: python tools/gl_isolated.py OUT [pytest args...]"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def summary(text):
    lines = [ln for ln in text.splitlines() if re.search(r"\b(passed|failed|error|skipped|no tests ran)\b", ln)]
    return lines[-1].strip("= ") if lines else ""


def main(out, extra):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, COSMIC_TEST_OPENGL="1", PYTHONFAULTHANDLER="1")
    rows, began = [], time.perf_counter()
    for f in sorted((ROOT / "tests").glob("test_*.py")):
        t0 = time.perf_counter()
        p = subprocess.run([sys.executable, "-m", "pytest", str(f.relative_to(ROOT)), "-q", "-p", "no:cacheprovider", *extra],
                           cwd=ROOT, env=env, capture_output=True, text=True, errors="replace")
        text = p.stdout + p.stderr
        (out / f"{f.stem}.log").write_text(text, encoding="utf-8")
        code = p.returncode
        rows.append({"file": f.name, "exit": code, "exit_hex": f"{code & 0xFFFFFFFF:#010x}", "summary": summary(text),
                     "native_crash": code not in (0, 1, 2, 3, 4, 5) or "Windows fatal exception" in text,
                     "seconds": round(time.perf_counter() - t0, 1)})
        print(f"{f.name:32s} exit {code:>11d}  {rows[-1]['summary']}", flush=True)
    counts = {}
    for r in rows:
        for n, word in re.findall(r"(\d+) (passed|failed|skipped|errors?|deselected|xfailed|xpassed)", r["summary"]):
            counts[word] = counts.get(word, 0) + int(n)
    result = {"files": rows, "totals": counts, "all_exit_zero": all(r["exit"] == 0 for r in rows),
              "native_crashes": [r["file"] for r in rows if r["native_crash"]], "seconds": round(time.perf_counter() - began, 1),
              "python": sys.version.split()[0], "args": extra}
    (out / "isolated.json").write_bytes(json.dumps(result, indent=1).encode())
    print("totals", counts, "all exit 0:", result["all_exit_zero"], "native crashes:", result["native_crashes"])
    return 0 if result["all_exit_zero"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2:]))
