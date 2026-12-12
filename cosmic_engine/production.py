"""TEMPORAL-01/02: storage-aware, recoverable production (docs/TEMPORAL-01-02.md sections 16-22).

Four stages, each verifiable and each resumable without repeating the stage before it:

1. Render: lossless masters in segments of `segment_frames` (FFV1, 10-bit R'G'B' planes, one file per segment). While a
   segment renders, every frame's index, film time and SHA-256 (of the exact 10-bit planes written) is appended to a frame
   log. A segment is complete only when its manifest exists, parses, matches the configuration digest and frame range, and
   the master decodes to exactly the logged frames (count and hashes). A missing or corrupted manifest is rebuilt from the
   frame log and the master when they agree (no re-rendering); otherwise the segment is rendered again.
2. Encode: delivery batches of `batch_segments` verified segments, joined losslessly and encoded once (x265 10-bit, closed
   GOPs of `gop_frames`, no scene cuts, BT.709 limited range, chroma location left signalled), verified by frame count
   and decodability. A killed encode leaves only a partial file; the batch is encoded again from its masters.
3. Assemble: batches joined without re-encoding, spherical metadata restored, the result verified (codec, size, frame
   rate, frame count, continuous timestamps, colour tags, spherical boxes).
4. Retention: `keep` (default) never deletes a master. `bounded` deletes a batch's masters only after that batch's delivery
   is verified, and never the masters of a batch whose delivery is missing or unverified.

Safeguards: before every segment and batch the free space on the output drive must cover the estimated output plus the
configured reserve plus a page-file allowance while an encoder runs; free space is checked again during rendering and
encoding, and the stage stops cleanly (partial output kept as .partial, an explicit error raised) before the reserve is
reached. Encoders run one at a time, in their own processes; peak working set and committed memory are recorded.

Run: python -m cosmic_engine.production run|status|verify|assemble --preset I6-REF --frames FIRST STOP --out DIR [options]"""
from __future__ import annotations

import argparse
from dataclasses import asdict, dataclass, field, replace
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import time as clock

import numpy as np

GIB = 2 ** 30


class StorageError(RuntimeError):
    """Not enough free space to continue safely."""


class IntegrityError(RuntimeError):
    """An output does not match its records."""


@dataclass
class Plan:
    preset: str
    first: int
    stop: int
    out: str
    overrides: tuple = ()
    segment_frames: int = 120            # recovery checkpoint (2 s at 60 FPS)
    batch_segments: int = 5              # delivery batch (10 s): independently encoded, joined without re-encoding
    gop_frames: int = 120                # closed GOP length inside a batch
    crf: float = 12.0
    x265_params: str = ""                # extra x265 parameters (standard settings otherwise)
    retention: str = "keep"              # keep | bounded
    reserve_gib: float = 20.0            # never let free space fall below this
    pagefile_gib: float = 12.0           # allowance for page-file growth while an encoder runs
    master_mb_per_frame: float = 30.0    # estimate for 7680 x 3840 (measured 29 MB); scaled by pixel count
    delivery_mbps: float = 250.0         # estimate for the space check
    verify_hashes: bool = True           # decode every master and compare frame hashes when verifying
    spherical: bool = True
    extra: dict = field(default_factory=dict)

    # ------------------------------------------------------------------ layout
    def config(self):
        from .offline import PRESETS
        return PRESETS[self.preset].with_overrides(list(self.overrides))

    def segments(self) -> list[tuple[int, int]]:
        return [(a, min(a + self.segment_frames, self.stop)) for a in range(self.first, self.stop, self.segment_frames)]

    def batches(self) -> list[list[tuple[int, int]]]:
        s = self.segments()
        return [s[i:i + self.batch_segments] for i in range(0, len(s), self.batch_segments)]

    def root(self) -> Path:
        return Path(self.out)

    def seg_path(self, seg, kind):
        return self.root() / "masters" / f"seg_{seg[0]:06d}_{seg[1]:06d}.{kind}"

    def batch_path(self, batch, kind):
        return self.root() / "delivery" / f"batch_{batch[0][0]:06d}_{batch[-1][1]:06d}.{kind}"

    def frame_mb(self):
        c = self.config()
        return self.master_mb_per_frame * c.width * c.height / (7680 * 3840)


# ---------------------------------------------------------------------------------------------- safeguards
def free_gib(path: Path) -> float:
    path = Path(path)
    while not path.exists():
        path = path.parent
    return shutil.disk_usage(path).free / GIB


def require_space(plan: Plan, need_gib: float, what: str, encoder: bool = False) -> None:
    free = free_gib(plan.root())
    allowance = plan.pagefile_gib if encoder else 0.0
    if free < need_gib + plan.reserve_gib + allowance:
        raise StorageError(f"{what}: {free:.1f} GiB free; needs {need_gib:.1f} GiB + reserve {plan.reserve_gib:.1f}"
                           + (f" + page-file allowance {allowance:.1f}" if encoder else "") + " GiB")


def process_memory(handle) -> dict:
    import ctypes

    class Counters(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong), ("faults", ctypes.c_ulong)] + [(f"v{k}", ctypes.c_size_t) for k in range(8)]
    try:
        c = Counters()
        c.cb = ctypes.sizeof(c)
        ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(handle)), ctypes.byref(c), c.cb)
        return {"peak_working_set_gib": c.v0 / GIB, "peak_committed_gib": c.v7 / GIB}
    except (AttributeError, OSError):
        return {}


def write_json_atomic(path: Path, data) -> None:
    partial = path.with_name(path.name + ".partial")
    partial.write_text(json.dumps(data, indent=1), encoding="utf-8")
    partial.replace(path)


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


# ---------------------------------------------------------------------------------------------- masters
def planes(rgb16: np.ndarray) -> np.ndarray:
    """uint16 display frame (full 16-bit range) -> 10-bit G, B, R planes as written to the master."""
    code = np.round(rgb16.astype(np.float32) * (1023.0 / 65535.0)).astype(np.uint16)
    return np.ascontiguousarray(np.stack([code[..., 1], code[..., 2], code[..., 0]]))


def decoded_frames(master: Path, width: int, height: int):
    """Yield the raw bytes of each decoded frame of a master; stops early on a decoding error (truncation)."""
    size = width * height * 6
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-i", str(master), "-f", "rawvideo", "-pix_fmt", "gbrp10le", "-"],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=size)
    try:
        while True:
            buf = p.stdout.read(size)
            if len(buf) < size:
                break
            yield buf
    finally:
        p.stdout.close()
        p.wait()


def frame_log(plan: Plan, seg) -> list[dict]:
    path = plan.seg_path(seg, "frames.jsonl")
    out = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                out.append(json.loads(line))
            except ValueError:
                break                    # a line cut short by an interruption ends the log
    return out


def verify_segment(plan: Plan, seg, deep: bool | None = None) -> tuple[bool, str]:
    """(complete, reason). Rebuilds a missing or corrupted manifest from the frame log when the master agrees with it."""
    cfg = plan.config()
    deep = plan.verify_hashes if deep is None else deep
    master, manifest = plan.seg_path(seg, "mkv"), plan.seg_path(seg, "json")
    if not master.exists():
        return False, "no master"
    man = read_json(manifest)
    rebuilt = False
    if man is None:
        log = frame_log(plan, seg)
        if [e["index"] for e in log] != list(range(*seg)):
            return False, "manifest missing or corrupt and the frame log is incomplete"
        man = {"digest": cfg.digest(), "frames": list(seg), "hashes": [e["sha256"] for e in log], "times": [e["t"] for e in log],
               "rebuilt_from_frame_log": True}
        rebuilt, deep = True, True        # a rebuilt manifest is only trusted after a full decode
    if man.get("digest") != cfg.digest():
        return False, f"configuration digest {man.get('digest')} differs from {cfg.digest()}"
    if man.get("frames") != list(seg) or len(man.get("hashes", [])) != seg[1] - seg[0]:
        return False, "frame range or count differs"
    if deep:
        n = 0
        for k, buf in enumerate(decoded_frames(master, cfg.width, cfg.height)):
            if k >= len(man["hashes"]) or hashlib.sha256(buf).hexdigest() != man["hashes"][k]:
                return False, f"decoded frame {seg[0] + k} differs from its record"
            n += 1
        if n != seg[1] - seg[0]:
            return False, f"master decodes to {n} frames, expected {seg[1] - seg[0]}"
    if rebuilt:
        write_json_atomic(manifest, man)
        return True, "manifest rebuilt from the frame log and verified"
    return True, "verified" if deep else "manifest consistent"


def render_segment(plan: Plan, seg, renderer=None, log=print) -> dict:
    """Render one segment to a lossless master (resumable at segment granularity)."""
    from .offline import FILM_SECONDS, OfflineRenderer, Shot
    cfg = plan.config()
    master, manifest, flog = plan.seg_path(seg, "mkv"), plan.seg_path(seg, "json"), plan.seg_path(seg, "frames.jsonl")
    master.parent.mkdir(parents=True, exist_ok=True)
    n = seg[1] - seg[0]
    require_space(plan, n * plan.frame_mb() / 1024, f"segment {seg}")
    partial = master.with_name(master.name + ".partial")
    for p in (partial, flog, manifest):
        p.unlink(missing_ok=True)
    own = renderer is None
    renderer = renderer or OfflineRenderer(cfg, require_renderer="RTX 3050")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "gbrp10le",
           "-s", f"{cfg.width}x{cfg.height}", "-framerate", str(cfg.fps), "-i", "-", "-c:v", "ffv1", "-level", "3",
           "-slices", "24", "-slicecrc", "1", "-g", "1", "-f", "matroska", str(partial)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    film = Shot("film", 0.0, FILM_SECONDS)
    hashes, times, began = [], [], clock.perf_counter()
    try:
        with open(flog, "a", encoding="utf-8") as fl:
            for index in range(*seg):
                if free_gib(plan.root()) < plan.reserve_gib:
                    raise StorageError(f"free space fell below the reserve during segment {seg}; partial master kept")
                rgb, meta = renderer.render(index / cfg.fps, film)
                if rgb.dtype != np.uint16:
                    raise ValueError("production masters need 10-bit output (output_bits = 10)")
                p = planes(rgb)
                ff.stdin.write(memoryview(p).cast("B"))
                h = hashlib.sha256(p.tobytes(order="C")).hexdigest()     # identical bytes to decoded gbrp10le
                fl.write(json.dumps({"index": index, "t": meta["film_seconds"], "sha256": h,
                                     "samples": meta["temporal_samples"]}) + "\n")
                fl.flush()
                hashes.append(h)
                times.append(meta["film_seconds"])
        ff.stdin.close()
        if ff.wait() != 0:
            raise IntegrityError(f"FFV1 writer failed for segment {seg}")
    except BaseException:
        if ff.poll() is None:
            ff.stdin.close()
            ff.wait()
        raise
    finally:
        if own:
            renderer.close()
    partial.replace(master)
    man = {"digest": cfg.digest(), "frames": list(seg), "hashes": hashes, "times": times, "render_s": clock.perf_counter() - began,
           "writer_memory": process_memory(ff._handle), "master_bytes": master.stat().st_size}
    write_json_atomic(manifest, man)
    ok, why = verify_segment(plan, seg, deep=True)
    if not ok:
        raise IntegrityError(f"segment {seg} failed verification after rendering: {why}")
    log(f"segment {seg}: {n} frames, {man['master_bytes'] / 1e9:.2f} GB, {man['render_s']:.0f} s")
    return man


# ---------------------------------------------------------------------------------------------- delivery
def x265_args(plan: Plan) -> list[str]:
    params = f"log-level=error:keyint={plan.gop_frames}:min-keyint={plan.gop_frames}:no-open-gop=1:scenecut=0:chromaloc=0"
    if plan.x265_params:
        params += ":" + plan.x265_params
    return ["-c:v", "libx265", "-preset", "medium", "-crf", str(plan.crf), "-profile:v", "main10", "-tag:v", "hvc1",
            "-x265-params", params, "-pix_fmt", "yuv420p10le"]


def delivery_filter(cfg) -> str:
    from .delivery import DELIVERY
    trc = DELIVERY[cfg.delivery].tag if cfg.delivery else "bt709"
    return ("scale=out_color_matrix=bt709:out_range=tv:out_chroma_loc=left,"
            f"setparams=color_primaries=bt709:color_trc={trc}:colorspace=bt709:range=tv")


def encode_batch(plan: Plan, batch, log=print) -> dict:
    cfg = plan.config()
    for seg in batch:
        ok, why = verify_segment(plan, seg)
        if not ok:
            raise IntegrityError(f"batch needs segment {seg}: {why}")
    out, record = plan.batch_path(batch, "mp4"), plan.batch_path(batch, "json")
    out.parent.mkdir(parents=True, exist_ok=True)
    n = batch[-1][1] - batch[0][0]
    require_space(plan, plan.delivery_mbps * n / cfg.fps / 8 / 1024, f"batch {batch[0][0]}-{batch[-1][1]}", encoder=True)
    partial = out.with_name(out.stem + ".partial.mp4")
    lst = out.with_name(out.stem + ".concat.txt")
    lst.write_text("".join(f"file '{plan.seg_path(s, 'mkv').resolve().as_posix()}'\n" for s in batch), encoding="utf-8")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-vf", delivery_filter(cfg), *x265_args(plan), "-r", str(cfg.fps), str(partial)]
    began = clock.perf_counter()
    p = subprocess.Popen(cmd)
    low = free_gib(plan.root())
    while p.poll() is None:
        low = min(low, free_gib(plan.root()))
        if low < plan.reserve_gib:
            p.kill()
            p.wait()
            raise StorageError(f"free space fell below the reserve while encoding batch {batch[0][0]}; partial output kept")
        clock.sleep(0.5)
    if p.returncode != 0:
        raise IntegrityError(f"encoder failed ({p.returncode}) for batch {batch[0][0]}")
    frames = count_frames(partial)
    if frames != n:
        raise IntegrityError(f"batch {batch[0][0]} encoded {frames} frames, expected {n}")
    partial.replace(out)
    lst.unlink(missing_ok=True)
    rec = {"segments": [list(s) for s in batch], "frames": n, "digest": cfg.digest(), "crf": plan.crf, "gop": plan.gop_frames,
           "command": cmd, "encode_s": clock.perf_counter() - began, "encoder_memory": process_memory(p._handle),
           "bytes": out.stat().st_size, "sha256": hashlib.sha256(out.read_bytes()).hexdigest(), "free_gib_min": low}
    write_json_atomic(record, rec)
    log(f"batch {batch[0][0]}-{batch[-1][1]}: {n} frames, {rec['bytes'] / 1e6:.0f} MB, {rec['encode_s']:.0f} s")
    if plan.retention == "bounded":
        for seg in batch:
            for kind in ("mkv",):
                plan.seg_path(seg, kind).unlink(missing_ok=True)
            m = read_json(plan.seg_path(seg, "json")) or {}
            m["master_deleted_after_batch"] = out.name
            write_json_atomic(plan.seg_path(seg, "json"), m)
    return rec


def count_frames(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return -1


def verify_batch(plan: Plan, batch) -> tuple[bool, str]:
    out, rec = plan.batch_path(batch, "mp4"), read_json(plan.batch_path(batch, "json"))
    if not out.exists() or rec is None:
        return False, "missing"
    if rec.get("digest") != plan.config().digest() or rec.get("segments") != [list(s) for s in batch]:
        return False, "record differs from the plan"
    if hashlib.sha256(out.read_bytes()).hexdigest() != rec.get("sha256"):
        return False, "file differs from its record"
    return True, "verified"


def assemble(plan: Plan, audio: str | None = None, log=print) -> dict:
    from . import media
    cfg = plan.config()
    batches = plan.batches()
    for b in batches:
        ok, why = verify_batch(plan, b)
        if not ok:
            raise IntegrityError(f"batch {b[0][0]}: {why}")
    final = plan.root() / "film.mp4"
    joined = plan.root() / "film.joined.partial.mp4"
    lst = plan.root() / "film.concat.txt"
    lst.write_text("".join(f"file '{plan.batch_path(b, 'mp4').resolve().as_posix()}'\n" for b in batches), encoding="utf-8")
    cmd = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst)]
    if audio:
        cmd += ["-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "256k", "-shortest"]
    cmd += ["-c:v", "copy", str(joined)]
    subprocess.run(cmd, check=True)
    tagged = plan.root() / "film.partial.mp4"
    if plan.spherical:
        media.make_spherical(joined, tagged)
        joined.unlink()
    else:
        joined.replace(tagged)
    report = check_film(tagged, plan.stop - plan.first, cfg)
    if report["problems"]:
        raise IntegrityError(f"assembled film failed checks: {report['problems']}")
    tagged.replace(final)
    lst.unlink(missing_ok=True)
    report["file"] = final.name
    write_json_atomic(plan.root() / "film.json", report)
    log(f"film: {report['frames']} frames, {final.stat().st_size / 1e6:.0f} MB")
    return report


def check_film(path: Path, frames: int, cfg) -> dict:
    from . import media
    info = media.probe(path)
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "packet=pts_time", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True, check=True)
    pts = sorted(float(x) for x in r.stdout.split() if x.strip())
    steps = np.diff(pts) if len(pts) > 1 else np.array([])
    chroma = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=chroma_location,color_range",
                             "-of", "json", str(path)], capture_output=True, text=True, check=True)
    loc = json.loads(chroma.stdout)["streams"][0].get("chroma_location")
    problems = []
    if info["codec"] != "hevc":
        problems.append(f"codec {info['codec']}")
    if (info["width"], info["height"]) != (cfg.width, cfg.height):
        problems.append(f"size {info['width']}x{info['height']}")
    if len(pts) != frames:
        problems.append(f"{len(pts)} frames, expected {frames}")
    if steps.size and (np.abs(steps - 1.0 / cfg.fps) > 0.5e-3).any():
        problems.append("discontinuous timestamps")
    if info["color"] != ["tv", "bt709", "bt709", (cfg.delivery and __import__("cosmic_engine.delivery", fromlist=["DELIVERY"]).DELIVERY[cfg.delivery].tag) or "bt709"]:
        problems.append(f"colour tags {info['color']}")
    if cfg.projection == "equirectangular" and not any(b.endswith("/sv3d/proj/equi") for b in info["spherical_boxes"]):
        problems.append("spherical metadata missing")
    if loc != "left":
        problems.append(f"chroma location {loc}")
    return {"frames": len(pts), "frame_rate": info["frame_rate"], "size": [info["width"], info["height"]], "pix_fmt": info["pix_fmt"],
            "color": info["color"], "chroma_location": loc, "spherical_boxes": info["spherical_boxes"], "duration_s": info["duration_s"],
            "timestamp_steps": sorted({round(float(x), 6) for x in steps}), "problems": problems}


# ---------------------------------------------------------------------------------------------- driver
def status(plan: Plan, deep: bool = False) -> dict:
    segs = {f"{a}-{b}": verify_segment(plan, (a, b), deep=deep) for a, b in plan.segments()}
    batches = {f"{b[0][0]}-{b[-1][1]}": verify_batch(plan, b) for b in plan.batches()}
    partials = [p.name for p in plan.root().rglob("*.partial*")] if plan.root().exists() else []
    return {"segments": segs, "batches": batches, "partials": partials, "free_gib": free_gib(plan.root())}


def run(plan: Plan, log=print, keep_renderer: bool = True, stop_after: str | None = None) -> dict:
    """Render what is missing, encode what is missing, assemble. Each stage resumes from verified outputs only."""
    plan.root().mkdir(parents=True, exist_ok=True)
    write_json_atomic(plan.root() / "plan.json", asdict(plan))
    renderer, made = None, {"rendered": [], "encoded": []}
    try:
        for batch in plan.batches():
            if verify_batch(plan, batch)[0]:
                continue
            for seg in batch:
                ok, why = verify_segment(plan, seg)
                if ok:
                    continue
                if plan.seg_path(seg, "json").exists() and "digest" in why:
                    raise IntegrityError(f"segment {seg}: {why}; remove it explicitly to re-render (expensive work is not overwritten)")
                if renderer is None and keep_renderer:
                    from .offline import OfflineRenderer
                    renderer = OfflineRenderer(plan.config(), require_renderer="RTX 3050")
                render_segment(plan, seg, renderer=renderer, log=log)
                made["rendered"].append(list(seg))
            if stop_after == "render":
                continue
            if renderer is not None:           # the encoder runs alone: release the renderer's memory first
                renderer.close()
                renderer = None
            encode_batch(plan, batch, log=log)
            made["encoded"].append([batch[0][0], batch[-1][1]])
    finally:
        if renderer is not None:
            renderer.close()
    if stop_after is None:
        made["film"] = assemble(plan, log=log)
    return made


def main():
    ap = argparse.ArgumentParser(description="Storage-aware, recoverable production (TEMPORAL-01/02).")
    ap.add_argument("command", choices=("run", "status", "verify", "assemble"))
    ap.add_argument("--preset", required=True)
    ap.add_argument("--set", nargs="*", default=[], metavar="KEY=VALUE")
    ap.add_argument("--frames", type=int, nargs=2, required=True)
    ap.add_argument("--out", required=True)
    for name, kind in (("segment-frames", int), ("batch-segments", int), ("gop-frames", int), ("crf", float), ("reserve-gib", float), ("pagefile-gib", float)):
        ap.add_argument(f"--{name}", type=kind)
    ap.add_argument("--retention", choices=("keep", "bounded"))
    args = ap.parse_args()
    plan = Plan(args.preset, args.frames[0], args.frames[1], args.out, tuple(args.set))
    for k in ("segment_frames", "batch_segments", "gop_frames", "crf", "reserve_gib", "pagefile_gib", "retention"):
        if getattr(args, k) is not None:
            plan = replace(plan, **{k: getattr(args, k)})
    if args.command == "run":
        print(json.dumps(run(plan), indent=1))
    elif args.command == "assemble":
        print(json.dumps(assemble(plan), indent=1))
    else:
        print(json.dumps(status(plan, deep=args.command == "verify"), indent=1))


if __name__ == "__main__":
    main()
