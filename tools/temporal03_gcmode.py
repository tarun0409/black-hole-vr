"""TEMPORAL-01/03 section 4: pytest plugin that controls Python's cyclic garbage collector during a GL test run.

Load with pytest -p temporal03_gcmode (tools/ on PYTHONPATH); COSMIC_GC_MODE selects:
  collect   gc.collect() before every test's setup: garbage from earlier tests (such as windows "destroyed" with
            moderngl_window's no-op destroy()) is finalised between tests, never inside one
  off       gc.disable() for the whole run: cyclic garbage is never finalised
  sky       gc.collect() only immediately before each test of tests/test_sky01.py
Records each forced collection's count to COSMIC_GC_LOG (JSON lines) when set. Changes no GL state itself."""
from __future__ import annotations

import gc
import json
import os

MODE = os.environ.get("COSMIC_GC_MODE", "collect")
LOG = os.environ.get("COSMIC_GC_LOG")


def _log(**kw):
    if LOG:
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(json.dumps(kw) + "\n")


def pytest_configure(config):
    if MODE == "off":
        gc.disable()
    _log(mode=MODE)


def pytest_runtest_setup(item):
    if MODE == "collect" or (MODE == "sky" and "test_sky01.py" in item.nodeid):
        n = gc.collect()
        if n:
            _log(test=item.nodeid, collected=n)
