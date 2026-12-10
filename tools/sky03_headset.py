"""SKY-01/03 sections 12 and 14: headset diagnostic (7680 x 3840 mono equirectangular, HEVC, spherical metadata).

Segments (sky02g, D09-S1-R3 economical lensing: point-strip + line-emission-exact, production shutter and schedule):
  1 distant        still, 60 r_g, facing the hole: the black hole with the galactic band
  2 galaxy-400     still, 40 r_g, the view centred on the neighbour galaxy's primary image (accepted 400 kpc)
  3 galaxy-250     the same with the galaxy at 250 kpc (comparison alternative)
  4 approach       moving, 2 s at 60 FPS of the cut-14rg shot (close approach), production CLI
  5 strong-field   moving, 1 s at 60 FPS of the photon-sphere shot (review orientation yaw 48, pitch 4)
  6 rear           still, photon-sphere vicinity, rear-facing (yaw 180): the dark rear sky
Stills are saved as PNG and as 2:1 JPEG (q95) for photo viewers, and held for 4-5 s in the video. Encodes
(cosmic_engine.media, libx265 medium CRF 16, yuv420p BT.709 limited, V1 + V2 spherical tags):
  headset/<segment>.mp4 per segment, and headset/tour.mp4 (all six in order, 60 FPS) for direct Quest 3 playback and an
  eventual unlisted YouTube comparison. The pre-encoding against decoded metrics of tools/sky02_encode.py (point-source
  retention, dark crushing, temporal) are computed on the approach segment and the tour's stills.
Run from the project venv: python tools/sky03_headset.py
"""
from dataclasses import replace
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
OUT = ROOT / "renders/refinements/SKY-01/03/headset"
SETTINGS = ["sky_model=sky02g", "lens_footprint=point-strip", "lens_disk=line-emission-exact"]
PATH35 = ROOT / "renders/refinements/SKY-01/02/galaxy_path-gal_side-1-gal_offset_deg35/galaxy_path.json"
W, H, FPS = 7680, 3840, 60
HOLD = {"distant": 4, "galaxy-400": 5, "galaxy-250": 5, "rear": 4}


def still(name, state, yaw, pitch, out, distance=None):
    import sky02_galaxy_path as GP
    from cosmic_engine.offline import PRESETS, OfflineRenderer, Shot
    from cosmic_engine import sky_catalogue as SC
    from PIL import Image
    t = GP.film_time(state)
    cfg = PRESETS["D09-S1-R3"].with_overrides(SETTINGS)
    cfg = replace(cfg, width=W, height=H)
    r = OfflineRenderer(cfg, "RTX 3050")
    try:
        if distance is not None:
            st = replace(SC.preset("sky02g"), gal_distance_kpc=float(distance))
            m = SC.model_catalogue(st)
            r.view.sky.sources = tuple(SC.galaxy_sources_v2(st, SC.galactic_frame(st.centre_angle_deg), r.view.sky.scale, m["dust_column_av"]))
        rgb, meta = r.render(t, Shot(name, t - 1.0, t + 1.0, float(yaw), float(pitch)))
        Image.fromarray(rgb).save(out, compress_level=1)
        Image.fromarray(rgb).save(Path(out).with_suffix(".jpg"), quality=95)
        Path(str(out) + ".json").write_text(json.dumps(dict(state=state, film_time=t, yaw=float(yaw), pitch=float(pitch),
                                                             observer_radius=float(r.state(t)["observer_radius"]), galaxy_distance_kpc=distance or 400.0)))
    finally:
        r.close()


def galaxy_yaw_pitch(state="40"):
    v = json.loads(PATH35.read_text())[state]["images"][0]["direction"]
    return float(np.degrees(np.arctan2(v[0], -v[2]))), float(np.degrees(np.arcsin(v[1])))


def motion(shot, seconds, out):
    from cosmic_engine.offline import InfallTimeline, PRESETS, RadialInfall, frame_range, representative_shots
    cfg = PRESETS["D09-S1-R3"].with_overrides(SETTINGS)
    s = representative_shots(RadialInfall(cfg.fall_start), InfallTimeline(cfg.video_minutes * 60.0))[shot]
    first = frame_range(s, cfg.fps)[0]
    n = int(seconds * cfg.fps)
    subprocess.run([sys.executable, "-m", "cosmic_engine.offline", "--preset", "D09-S1-R3", "--set", *SETTINGS, "--shot", shot,
                    "--frames", str(first), str(first + n), "--out", str(out), "--require-renderer", "RTX 3050"], check=True, cwd=ROOT)
    return first, n


def encode_segment(src, out, still_seconds=None, start=0):
    """HEVC master (the production arguments) of a PNG sequence or a held still; spherical tags."""
    from cosmic_engine import media
    if out.exists():
        return
    partial = out.with_name(out.stem + ".partial.mp4")
    if still_seconds:
        inp = ["-loop", "1", "-framerate", str(FPS), "-t", str(still_seconds), "-i", str(src)]
    else:
        inp = ["-framerate", str(FPS), "-start_number", str(start), "-i", str(Path(src) / "frame_%06d.png")]
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *inp, *media._output_arguments("hevc-master", FPS, None), str(partial)]
    subprocess.run(cmd, check=True)
    media.make_spherical(partial, out)
    partial.unlink()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    gy, gp = galaxy_yaw_pitch()
    stills = {"distant": ("60", 0.0, 0.0, None), "galaxy-400": ("40", gy, gp, None), "galaxy-250": ("40", gy, gp, 250.0),
              "rear": ("photon-sphere", 180.0, 0.0, None)}
    for name, (state, yaw, pitch, dist) in stills.items():
        p = OUT / f"{name}.png"
        if not p.exists():
            subprocess.run([sys.executable, __file__, "--still", name, state, str(yaw), str(pitch), str(p), str(dist or "")], check=True)
    moving = {"approach": ("cut-14rg", 2.0), "strong-field": ("photon-sphere", 1.0)}
    starts = {}
    for name, (shot, seconds) in moving.items():
        d = OUT / f"{name}-frames"
        starts[name] = motion(shot, seconds, d)
    order = ["distant", "galaxy-400", "galaxy-250", "approach", "strong-field", "rear"]
    for name in order:
        if name in stills:
            encode_segment(OUT / f"{name}.png", OUT / f"{name}.mp4", still_seconds=HOLD[name])
        else:
            encode_segment(OUT / f"{name}-frames", OUT / f"{name}.mp4", start=starts[name][0])
    # Tour: concatenate the segment masters without re-encoding (identical encoder parameters), then tag.
    from cosmic_engine import media
    tour = OUT / "tour.mp4"
    if not tour.exists():
        lst = OUT / "tour.txt"
        lst.write_text("".join(f"file '{(OUT / (n + '.mp4')).as_posix()}'\n" for n in order))
        partial = OUT / "tour.partial.mp4"
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                        str(partial)], check=True)
        media.make_spherical(partial, tour)
        partial.unlink()
    info = {}
    for name in order + ["tour"]:
        p = OUT / f"{name}.mp4"
        probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                "stream=codec_name,profile,width,height,r_frame_rate,pix_fmt,color_space,color_range:format=duration,bit_rate",
                                "-of", "json", str(p)], capture_output=True, text=True, check=True)
        info[name] = json.loads(probe.stdout) | dict(bytes=p.stat().st_size)
    # Pre-encoding against decoded: the approach segment.
    import sky02_encode as E
    E.OUT, E.FRAMES, E.N = OUT, OUT / "approach-frames", int(2.0 * FPS)
    metrics = E.analyse(starts["approach"][0], "approach", (W, H))
    (OUT / "headset.json").write_text(json.dumps(dict(segments=order, stills={k: list(v[:3]) + [v[3] or 400.0] for k, v in stills.items()},
                                                      moving={k: dict(shot=v[0], seconds=v[1], first_frame=starts[k][0]) for k, v in moving.items()},
                                                      probe=info, approach_metrics=metrics), indent=1, default=str))
    print(json.dumps({k: (v["format"]["duration"], v["format"]["bit_rate"]) for k, v in info.items()}), flush=True)
    print(json.dumps(metrics["stars"]), json.dumps(metrics["dark"]), json.dumps(metrics["temporal"]), flush=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--still":
        a = sys.argv[2:]
        still(a[0], a[1], a[2], a[3], a[4], float(a[5]) if len(a) > 5 and a[5] else None)
    else:
        main()
