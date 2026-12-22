"""SCIENCE-01/15 matched display maps: E and P with the prescribed source, the /14 free-free controls and the three Compton-coupled heating laws, on one
trace per state and structure (tools/science14_maps with the /15 table sets, kinds and pairs; geometry, exposure and sky unchanged).
  bake OUT VARIANT STATE ... | pack OUT STATE ...     variants base, skin (skin70-C0.1), skinmu (skinmu-C0.1)"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "tools")]
import science14_maps as M  # noqa: E402

S14, S15 = (ROOT / "renders/refinements/SCIENCE-01" / n / "source" for n in ("14", "15"))
M.SETS = {"14rho": S14 / "rho", "14ramp": S14 / "ramp", "U": S15 / "uniform", "R": S15 / "rho", "M": S15 / "ramp"}
X = ("skin", "skinmu")
M.KINDS = {"plane": ("base", "plane"), "es": ("base", "es"), "volume": ("base", "volume"),
           **{f"es_{x}{t}": (x + t, "es") for x in X for t in ("", "U", "R", "M")}, "es_skin14rho": ("skin14rho", "es"), "es_skin14ramp": ("skin14ramp", "es"),
           "plane_skinU": ("skinU", "plane"), "plane_skinM": ("skinM", "plane")}
M.PAIRS = (("volume", "es"), ("volume", "plane"), *[(f"es_{x}{t}", f"es_{x}") for x in X for t in ("U", "R", "M")], *[(f"es_{x}{a}", f"es_{x}{b}") for x in X for a, b in (("U", "M"), ("R", "M"), ("U", "R"))],
           ("es_skinR", "es_skin14rho"), ("es_skinM", "es_skin14ramp"), ("es_skin14rho", "es_skin14ramp"), ("plane_skinU", "plane"), ("plane_skinM", "plane"), ("es_skinmuU", "es_skinU"))

if __name__ == "__main__":
    if sys.argv[1] == "bake":
        M.bake(sys.argv[2], sys.argv[3], sys.argv[4:])
    else:
        M.pack(sys.argv[2], sys.argv[3:])
        f = Path(sys.argv[2]) / "data" / "manifest.json"
        m = json.loads(f.read_text(encoding="utf-8"))
        m["study"] = "SCIENCE-01/15"
        f.write_text(json.dumps(m, indent=2, allow_nan=False), encoding="utf-8")
