"""TEMPORAL-01/01 section 25: matched, labelled motion clips from frames rendered once (no interpolation, no re-rendering).

  encoding   per 8K master window: a native 1024 x 512 crop, real time (60 FPS) and slowed four times by repeating each
             frame (labelled), master | light10-crf16 | 8bit-crf16 | light10-120M side by side
  regions    the photon-sphere master's seam, zenith and nadir regions, real time
  horizon    the 2048 x 1024 horizon-crossing clip (rendered by `python tools/temporal01_clips.py render-horizon`)
Clips are H.264 (CRF 12, yuv444p for the comparisons) in renders/refinements/TEMPORAL-01/01/clips/.
Run from the project venv: python tools/temporal01_clips.py encoding|regions|render-horizon"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
BASE = ROOT / "renders/refinements/TEMPORAL-01/01"
OUT = BASE / "clips"
CROPS = {"distant": (3328, 1664), "close-disk": (3328, 1600), "photon-sphere": (2600, 1664), "interior": (2200, 1664)}
FONT = "C\\:/Windows/Fonts/arial.ttf"


def label(text, y="12"):
    text = text.replace(",", " -").replace(":", " ").replace("(", "").replace(")", "")   # filter-graph separators
    return f"drawtext=fontfile='{FONT}':text='{text}':x=12:y={y}:fontsize=26:fontcolor=white:box=1:boxcolor=black@0.6"


def run(cmd):
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *cmd], check=True)


def encoding():
    OUT.mkdir(parents=True, exist_ok=True)
    for w, (x, y) in CROPS.items():
        folder = BASE / "encode" / w
        names = [("master.mkv", "lossless master"), ("light10-crf16.mp4", "hevc-light10 CRF 16"), ("8bit-crf16.mp4", "8-bit CRF 16"),
                 ("light10-120M.mp4", "light10 120 Mbit/s")]
        names = [(f, t) for f, t in names if (folder / f).exists()]
        inputs, chains = [], []
        for k, (f, t) in enumerate(names):
            inputs += ["-i", str(folder / f)]
            chains.append(f"[{k}:v]crop=1024:512:{x}:{y},scale=in_color_matrix=bt709:in_range=tv,format=rgb24,{label(t)}[v{k}]")
        layout = "|".join(["0_0", "w0_0", "0_h0", "w0_h0"][:len(names)])
        grid = "".join(f"[v{k}]" for k in range(len(names))) + f"xstack=inputs={len(names)}:layout={layout}:fill=black[g]"
        fc = ";".join(chains) + ";" + grid
        base = ["-filter_complex", fc + ";[g]" + label(f"{w}, frames as rendered, 60 FPS", "h-40") + "[o]", "-map", "[o]"]
        run(inputs + base + ["-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv444p", "-r", "60", str(OUT / f"encoding-{w}-realtime.mp4")])
        slow = ["-filter_complex", fc + ";[g]setpts=4*PTS," + label(f"{w}: SLOWED 4x by repeating frames (no interpolation)", "h-40") + "[o]", "-map", "[o]"]
        run(inputs + slow + ["-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv444p", "-r", "60", str(OUT / f"encoding-{w}-slow4x.mp4")])
        print(w, flush=True)


def regions():
    OUT.mkdir(parents=True, exist_ok=True)
    m = BASE / "encode/photon-sphere/master.mkv"
    for name, crop in (("seam", "crop=1024:512:7168:1664,"), ("zenith", "crop=1920:256:2880:0,"), ("nadir", "crop=1920:256:2880:3584,")):
        if name == "seam":
            fc = (f"[0:v]split[s0][s1];[s0]crop=512:512:7168:1664[a];[s1]crop=512:512:0:1664[b];[a][b]hstack,format=rgb24,"
                  + label("photon sphere: rear, across the longitude seam (centre line), 60 FPS") + "[o]")
        else:
            fc = f"[0:v]{crop}format=rgb24," + label(f"photon sphere: {name} band, 60 FPS") + "[o]"
        run(["-i", str(m), "-filter_complex", fc, "-map", "[o]", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv444p", str(OUT / f"region-{name}.mp4")])
        print(name, flush=True)


def render_horizon():
    """120 production frames (I6-REF schedule) at 2048 x 1024 around the horizon crossing (frame 14400), streamed."""
    from dataclasses import replace
    from cosmic_engine import offline as O
    cfg = replace(O.PRESETS["I6-REF"], width=2048, height=1024)
    out = OUT / "horizon"
    O.render_segment(cfg, O.Shot("film", 0.0, O.FILM_SECONDS), range(14340, 14460), out, require_renderer="RTX 3050", encode="hevc-light10")
    run(["-i", str(out / "hevc-light10.mp4"), "-vf", "scale=in_color_matrix=bt709:in_range=tv,format=rgb24," + label("I6-REF production frames 14340-14459 (238.9-241.0 s), horizon at frame 14400, 2048 x 1024, 60 FPS"),
         "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", str(OUT / "horizon-crossing.mp4")])


if __name__ == "__main__":
    {"encoding": encoding, "regions": regions, "render-horizon": render_horizon}[sys.argv[1]]()
