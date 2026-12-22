"""SCIENCE-01/15 independent-review bundle: renders/refinements/SCIENCE-01/15/independent-review.zip. Contents: tools/data/science15/BUNDLE-README.txt.
Checked after writing: CRC of every entry, unique safe paths, the report and the /14 clarifications equal to docs/ byte for byte, valid JSON, no local paths, the
patch giving exactly the changed files on a clean export of 911b463 (the completed /14 state), the enclosed sources against those hashed for the regression, the
compact lossless RGB16 decoding exactly, and the standalone reconstruction on a clean extraction. Solver states, full source tables, traced rays, map bases and the
runner's ZIP stay local, listed with hashes in local-files.json.
Run: python tools/science15_bundle.py"""
import hashlib
import io
import json
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import science02_bundle as B  # noqa: E402
from science05_bundle import manifest  # noqa: E402
from temporal03_bundle import scrub  # noqa: E402

BASE, B.START = ROOT / "renders/refinements/SCIENCE-01/15", "911b463"
S14 = ROOT / "renders/refinements/SCIENCE-01/14"
SKIP = ("brief/", "states/", "maps/", "source/", "cpu/vsample/", "cpu/film/")
TEXT = (".log", ".json", ".csv", ".txt", ".py", ".md", ".sh")
CASES, LAWS = ("none-C1", "skin70-C0.1", "skinmu-C0.1"), ("uniform", "rho", "ramp")


def table(law, case):
    """Compact float32 table set: T, rho on the column grid, I(r, lambda, u) and the band ratio to the prescribed source."""
    z, b = np.load(BASE / f"source/{law}/{case}.npz"), np.load(BASE / f"source/{law}/{case}-bands.npz")
    out = {k: z[k].astype(np.float32) for k in ("lam_em", "u", "mu_s", "main_r", "main_T", "main_rho", "main_I", "main_Teff", "main_m0", "main_F0", "held_r", "held_I", "held_T")}
    out["band_lng"] = b["lng"].astype(np.float32)
    out["band_log_ratio_Y"] = np.log(np.maximum(b["main_xyz"][..., 1], 1e-300) / np.maximum(b["main_xyz_control"][..., 1], 1e-300)).astype(np.float32)
    return packed(out)


def packed(out):
    buf = io.BytesIO()
    np.savez_compressed(buf, **out)
    return buf.getvalue()


def bench(case, law):
    """The benchmark state in double precision: J_nu(m), frequency faces and weights, every heating and cooling term, residual and flux."""
    import science15_solve as S
    c = S.state(case, S.BL.R14, law)
    r = c.rates(c.J, c.T, 1.0)
    mom, cool, heat, TC = c.compton_analytic(c.J, c.T)
    _, f, h, Hf, _ = c.eddington(c.J, c.T, 1.0)
    return packed(dict(m=c.m, dm=c.dm, rho=c.rho, z=c.z, T=c.T, T12=c.T12, T_C=TC, q=c.q, J=c.J, y=c.y, y_faces=np.sqrt(c.y[1:] * c.y[:-1]), nu=c.nu, weights=c.wn,
                       tau_es=S.KES * c.m, ff_emission=r["ff_em"], ff_absorption=r["ff_abs"], compton=r["compton"], compton_gross_cooling=cool, compton_gross_heating=heat,
                       compton_moment=mom, residual=r["ff_em"] - r["ff_abs"] + r["compton"] - c.q, F_faces=4 * np.pi * (c.wn * Hf).sum(1), H_surface=h * c.J[0],
                       F0=c.F0, Teff=c.Teff, m0=c.m0))


def index():
    a = json.loads((BASE / "tables/film15.json").read_text(encoding="utf-8"))
    lines = ["# SCIENCE-01/15 short index", "", "Report: SCIENCE-01-15.md. /14 clarifications: SCIENCE-01-14-clarifications.md. Code: code/. Contents: README.txt. "
             "Reconstruct: python reconstruct.py . (NumPy only).", "", "## E/P - 1 (percent) and absolute light", "",
             "| Structure | Source | Frame mean | Interior | Last | E/E0 last |", "| --- | --- | ---: | ---: | ---: | ---: |"]
    for c in a:
        for tag, e in a[c].items():
            v = e["E/P-1"]
            lines.append("| %s | %s | %+.3f | %+.3f | %+.3f | %s |" % (c, tag, v["frame_mean"], v["interior"], v["last"], "1" if tag == "prescribed" else "%.3f" % e["E/E0"]["last"]))
    return "\n".join(lines) + "\n"


def main():
    out, files, left = BASE / "independent-review.zip", B.changed(), []
    data = B.patch(files)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(ROOT / "tools/data/science15/BUNDLE-README.txt", "README.txt")
        z.writestr("INDEX.md", index())
        z.write(BASE / "brief/SCIENCE-01-15-Codex.md", "brief/SCIENCE-01-15-Codex.md")
        for d in ("SCIENCE-01-15", "SCIENCE-01-14-clarifications", "PHYSICS", "BENCHMARKS", "DECISIONS", "PROJECT_STATUS"):
            z.write(ROOT / f"docs/{d}.md", f"{d}.md")
        z.write(ROOT / "tools/science15/reconstruct.py", "reconstruct.py")
        z.writestr("code/science15-changes.patch", data)
        z.writestr("code/base-manifest.txt", manifest(B.START, files))
        z.writestr("code/final-manifest.txt", "\n".join(f"{hashlib.sha256((ROOT / f).read_bytes()).hexdigest()}  {f}" for f in files) + "\n")
        for f in files:
            z.write(ROOT / f, f"code/files/{f}")
        for law in LAWS:
            for c in CASES:
                z.writestr(f"profiles/tables/{c}-{law}.npz", table(law, c))
            for c in CASES + ("f70-C1", "f70-C0.04"):
                z.writestr(f"profiles/bench/{c}-{law}.npz", bench(c, law))
            for p in sorted((BASE / "cpu/film" / law).glob("*.json")):
                z.writestr(f"tables/state-{p.stem}-{law}.json", p.read_text(encoding="utf-8"))
        for p in sorted((BASE / "cpu/vsample").glob("*.json")):
            z.write(p, f"vsample/{p.name}")
        for t in ("rho", "ramp"):                                                                  # the /14 draws, reduced to what the estimators need
            for p in sorted((S14 / "cpu/vsample" / t).glob("*.json")):
                s = json.loads(p.read_text(encoding="utf-8"))
                keep = {k: s[k] for k in ("case", "state", "E_new_total", "E0_total", "V0_total", "strata")}
                keep["repeats"] = [[{k: r[k] for k in ("i", "stratum", "p", "w", "V0", "V_old", "V_new", "E0", "E_new")} for r in x["rays"]] for x in s["repeats"]]
                z.writestr(f"v14/draws-{p.stem}-{t}.json", json.dumps(keep))
        z.write(ROOT / "tools/data/science06/radii.txt", "tables/radii.txt")
        z.writestr("tables/frames.txt", (ROOT / "renders/refinements/SCIENCE-01/12/tables/frames.txt").read_text(encoding="utf-8"))
        for p in sorted(BASE.rglob("*")):
            name = p.relative_to(BASE).as_posix()
            if p.is_dir() or p == out:
                continue
            keep = not name.startswith(SKIP) or name.startswith(("source/", "maps/basis.json", "maps/bake", "cpu/film/")) and p.suffix in (".json", ".log")
            runner_png = name.startswith("display/") and p.suffix == ".png"
            if keep and p.suffix in TEXT:
                z.writestr(name, scrub(p.read_text(encoding="utf-8", errors="replace")))
            elif keep and p.suffix == ".png" and not runner_png:
                z.write(p, name)
            elif keep and p.suffix == ".npz" and name.startswith("analysis/compact-rgb16-"):
                z.write(p, name)
            else:
                left.append({"file": name, "bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        z.writestr("maps/data/manifest.json", (BASE / "maps/data/manifest.json").read_text(encoding="utf-8"))
        z.writestr("local-files.json", json.dumps(left, indent=1))
    report, corr = (ROOT / "docs/SCIENCE-01-15.md").read_bytes(), (ROOT / "docs/SCIENCE-01-14-clarifications.md").read_bytes()
    with zipfile.ZipFile(out) as z:
        bad, names = z.testzip(), z.namelist()
        leaks = [n for n in names if not n.endswith((".png", ".npz")) and Path.home().name.encode() in z.read(n)]
        for n in names:
            if n.endswith(".json"):
                json.loads(z.read(n))
        same = z.read("SCIENCE-01-15.md") == report and z.read("SCIENCE-01-14-clarifications.md") == corr
        ran = {f.lstrip("*"): h for h, f in (ln.split(None, 1) for ln in z.read("regression/sources.txt").decode().splitlines()[1:])}
        head = z.read("regression/sources.txt").decode().splitlines()[0].strip()
        stale = [f for f in files if f in ran and hashlib.sha256(z.read(f"code/files/{f}")).hexdigest() != ran[f]]
        at_head = {f for f in files if f not in ran and B.git("show", f"{head}:{f}", check=False) == (ROOT / f).read_bytes()}
        new = [f for f in files if f not in ran and f not in at_head]
        import science08_display as SD
        exact = {n: z.read(n) == (BASE / n).read_bytes() and all(v.dtype.name == "uint16" for v in SD.decode(BASE / n).values())
                 for n in names if n.startswith("analysis/compact-rgb16-")}
        with tempfile.TemporaryDirectory() as t:
            z.extractall(t)
            rec = subprocess.run([sys.executable, "-I", str(Path(t) / "reconstruct.py"), t], capture_output=True, text=True)
    (BASE / "reconstruct-check.txt").write_text(rec.stdout + rec.stderr, encoding="utf-8", newline="\n")
    ok, why = B.applies(data)
    print(out.relative_to(ROOT), round(out.stat().st_size / 2 ** 20, 1), "MiB", len(names), "entries | CRC", bad or "OK", "| duplicates", len(names) - len(set(names)),
          "| report+clarifications identical", same, hashlib.sha256(report).hexdigest()[:16], "| path leaks", leaks, "| patch applies to", B.START, ok, why,
          "| regression at", head[:7], "| unchanged since at HEAD", len(at_head), "| changed since the regression", stale, "| added since", new,
          "| compact evidence", exact, "| reconstruct exit", rec.returncode, "| files kept locally", len(left))


if __name__ == "__main__":
    main()
