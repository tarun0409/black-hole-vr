"""TEMPORAL-01/02 and 01/03: storage-aware, recoverable production (docs/TEMPORAL-01-02.md sections 16-22, TEMPORAL-01-03.md).

Four stages, each verifiable and each resumable without repeating the stage before it:

1. Render: lossless masters in segments of `segment_frames` (FFV1, 10-bit R'G'B' planes, one file per segment). While a
   segment renders, every frame's index, film time and SHA-256 (of the exact 10-bit planes written) is appended to a frame
   log. A segment is complete only when its manifest exists, parses, matches the configuration digest and frame range, and
   the master decodes to exactly the logged frames (count and hashes). A missing or corrupted manifest is rebuilt from the
   frame log and the master when they agree (no re-rendering); otherwise the segment is rendered again.
   Initial validation decodes the whole master once and records the SHA-256 of the file's bytes in the manifest.
   Later checks (resume, status, before encoding) compare the file's bytes with that record, which is equivalent
   evidence for an unchanged file at a fraction of the cost; a mismatch falls back to a full decode. A full decode is
   always repeated before bounded retention deletes a master (`verify --deep`, or the delivery content check below).
2. Encode: delivery batches of `batch_segments` verified segments, joined losslessly and encoded once (x265 10-bit, closed
   GOPs of `gop_frames`, no scene cuts, BT.709 limited range, chroma location left signalled), verified by frame count,
   continuous timestamps and a content check: every delivered frame is decoded and compared with its master (luma RMS
   and 99.9th percentile in 10-bit codes against `delivery_rms_max` / `delivery_p999_max`), and the decoded frames'
   SHA-256 are recorded with the file's SHA-256, so a later corruption or substitution is detectable without the
   masters. Only then is the batch record written: a killed, truncated or failing encode leaves only a partial file and
   the batch is encoded again from its masters. The encoder is stopped if machine-wide commit charge or available
   memory crosses its limit.
3. Assemble: batches joined without re-encoding, spherical metadata restored, the result verified (codec, size, frame
   rate, frame count, continuous timestamps, colour tags, spherical boxes).
4. Retention: `keep` (default) never deletes a master. `bounded` deletes a batch's masters only after that batch's delivery
   has passed the content check against those masters, and never the masters of a batch whose delivery is missing or
   unverified. Consequence: after deletion the verified lossy delivery remains, and the frames can be re-rendered
   deterministically from the recorded provenance (code commit, configuration digest, shader and asset hashes, renderer
   and driver) on an equivalent environment, but the original lossless masters are no longer directly recoverable; a
   corrupted delivery of such a batch must be re-rendered. Bit-identical re-rendering has been observed only on this
   machine and driver; it is not promised across drivers or machines.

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
    segment_frames: int = 60             # recovery checkpoint (1 s at 60 FPS)
    batch_segments: int = 3              # delivery batch (180 frames, 3 s; the longest measured in TEMPORAL-01/03, whose x265
                                         # memory did not grow from 60 to 180 frames); independently encoded, joined without re-encoding
    gop_frames: int = 60                 # closed GOP length inside a batch (aligned with the checkpoints)
    crf: float = 12.0
    x265_params: str = "frame-threads=1:pools=8"   # TEMPORAL-01/03: pictures identical to x265's defaults, 12.2 instead of
                                                   # 14.2 GiB committed at 8K (the defaults exceed this machine's commit envelope)
    retention: str = "keep"              # keep | bounded
    reserve_gib: float = 20.0            # never let free space fall below this
    pagefile_gib: float = 12.0           # allowance for page-file growth while an encoder runs
    master_mb_per_frame: float = 30.0    # estimate for 7680 x 3840 (measured 29 MB); scaled by pixel count
    delivery_mbps: float = 250.0         # estimate for the space check
    verify_hashes: bool = True           # check masters against their records (file hash after the initial decode)
    delivery_check: bool = True          # decode each delivery and compare it with its masters before accepting it
    delivery_rms_max: float = 8.0        # per-frame luma RMS bound, 10-bit codes (CRF 12 measures about 1.5-3)
    delivery_p999_max: float = 64.0      # per-frame 99.9th-percentile bound, 10-bit codes
    commit_fraction_max: float = 0.90    # stop the encoder above this fraction of the machine's commit limit
    available_gib_min: float = 0.0       # optional floor on available physical memory (0: off; commit is the limit)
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


def machine_memory() -> dict:
    """Machine-wide commit charge, commit limit and available physical memory (GiB; Windows)."""
    import ctypes

    class PerfInfo(ctypes.Structure):
        _fields_ = [("cb", ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ("CommitTotal", "CommitLimit", "CommitPeak", "PhysicalTotal",
                                                                             "PhysicalAvailable", "SystemCache", "KernelTotal", "KernelPaged",
                                                                             "KernelNonpaged", "PageSize")] + [(n, ctypes.c_ulong) for n in ("h", "p", "t")]
    try:
        p = PerfInfo()
        p.cb = ctypes.sizeof(p)
        ctypes.windll.psapi.GetPerformanceInfo(ctypes.byref(p), p.cb)
        g = p.PageSize / GIB
        return {"commit_gib": p.CommitTotal * g, "commit_limit_gib": p.CommitLimit * g, "available_gib": p.PhysicalAvailable * g}
    except (AttributeError, OSError):
        return {}


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 24), b""):
            h.update(chunk)
    return h.hexdigest()


def provenance(plan: "Plan", renderer=None) -> dict:
    """What deterministic re-rendering needs: code version, configuration, shader and source hashes, environment."""
    import platform
    import sys
    root = Path(__file__).resolve().parent
    rec = {"preset": plan.preset, "overrides": list(plan.overrides), "digest": plan.config().digest(), "config": asdict(plan.config()),
           "python": platform.python_version(), "numpy": np.__version__,
           "shaders": {p.name: file_sha256(p) for p in sorted((root / "shaders").glob("*")) if p.is_file()},
           "sources": {p.name: file_sha256(p) for p in sorted(root.glob("*.py"))}}
    for mod in ("moderngl", "moderngl_window", "pyglet", "glcontext"):
        try:
            rec[mod] = getattr(__import__(mod), "__version__", "unknown")
        except ImportError:
            pass
    try:
        rec["git_commit"] = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, cwd=root).stdout.strip()
        rec["git_dirty"] = bool(subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True,
                                               cwd=root).stdout.strip())
    except OSError:
        pass
    try:
        rec["ffmpeg"] = subprocess.run(["ffmpeg", "-version"], capture_output=True, text=True).stdout.splitlines()[0]
    except (OSError, IndexError):
        pass
    if renderer is not None:
        rec["gl"] = {k: renderer.ctx.info.get(k) for k in ("GL_VENDOR", "GL_RENDERER", "GL_VERSION")}
    rec["platform"] = sys.platform
    return rec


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


def ffmpeg_frames(args: list, size: int):
    """Raw frames of `size` bytes from ffmpeg (`args`: inputs and filters, without output), through a pipe. Stops early when
    ffmpeg stops (a decoding error or truncation shows as fewer frames). TEMPORAL-01/03 tried a localhost socket (about
    8x the pipe's 70 MB/s for one stream), but with an FFV1 decoder and two delivery decoders open under memory pressure its
    receives failed intermittently with WSAENOBUFS; an integrity check must not depend on that, so production keeps the pipe
    (FFV1 decoding itself costs about 1.65 s per 8K frame, the pipe about 0.6 s more)."""
    p = subprocess.Popen(["ffmpeg", "-v", "error", *args, "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                         bufsize=0)
    try:
        while True:
            buf = bytearray(size)
            mv, got = memoryview(buf), 0
            while got < size:
                k = p.stdout.readinto(mv[got:])
                if not k:
                    break
                got += k
            if got < size:
                break
            yield bytes(buf) if size < (1 << 20) else buf
    finally:
        p.stdout.close()
        if p.poll() is None:
            p.kill()
        p.wait()


def decoded_frames(master: Path, width: int, height: int):
    """Yield the raw bytes (gbrp10le) of each decoded frame of a master; stops early on a decoding error (truncation)."""
    yield from ffmpeg_frames(["-i", str(master), "-pix_fmt", "gbrp10le"], width * height * 6)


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
    """(complete, reason). Rebuilds a missing or corrupted manifest from the frame log when the master agrees with it.
    deep=True decodes the master and compares every frame hash; None (default, with verify_hashes) compares the file's
    bytes with the SHA-256 recorded at its last full decode, decoding again only when there is none or it differs."""
    cfg = plan.config()
    explicit = deep is True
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
    if deep and not explicit and not rebuilt and man.get("file_sha256") and man.get("file_bytes") == master.stat().st_size:
        if file_sha256(master) == man["file_sha256"]:
            return True, "file unchanged since its full verification"
    if deep:
        n = 0
        for k, buf in enumerate(decoded_frames(master, cfg.width, cfg.height)):
            if k >= len(man["hashes"]) or hashlib.sha256(buf).hexdigest() != man["hashes"][k]:
                return False, f"decoded frame {seg[0] + k} differs from its record"
            n += 1
        if n != seg[1] - seg[0]:
            return False, f"master decodes to {n} frames, expected {seg[1] - seg[0]}"
        digest, size = file_sha256(master), master.stat().st_size
        if man.get("file_sha256") != digest or man.get("file_bytes") != size:
            man["file_sha256"], man["file_bytes"] = digest, size
            if not rebuilt:
                write_json_atomic(manifest, man)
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
    film = Shot("film", 0.0, cfg.video_minutes * 60.0 if cfg.journey else FILM_SECONDS)
    hashes, times, began = [], [], clock.perf_counter()
    try:
        with open(flog, "a", encoding="utf-8") as fl:
            for index in range(*seg):
                if free_gib(plan.root()) < plan.reserve_gib:
                    raise StorageError(f"free space fell below the reserve during segment {seg}; partial master kept")
                t0 = clock.perf_counter()
                rgb, meta = renderer.render(index / cfg.fps, film)
                t1 = clock.perf_counter()
                if rgb.dtype != np.uint16:
                    raise ValueError("production masters need 10-bit output (output_bits = 10)")
                p = planes(rgb)
                h = hashlib.sha256(p.tobytes(order="C")).hexdigest()     # identical bytes to decoded gbrp10le
                t2 = clock.perf_counter()
                ff.stdin.write(memoryview(p).cast("B"))
                t3 = clock.perf_counter()
                timing = {k: round(v, 4) for k, v in meta.get("timing", {}).items() if isinstance(v, (int, float))}
                fl.write(json.dumps({"index": index, "t": meta["film_seconds"], "sha256": h, "samples": meta["temporal_samples"],
                                     "render_s": round(t1 - t0, 4), "pack_hash_s": round(t2 - t1, 4), "write_s": round(t3 - t2, 4),
                                     "timing": timing}) + "\n")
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
    t0 = clock.perf_counter()
    ok, why = verify_segment(plan, seg, deep=True)
    if not ok:
        raise IntegrityError(f"segment {seg} failed verification after rendering: {why}")
    man = read_json(manifest)
    man["verify_s"] = clock.perf_counter() - t0
    write_json_atomic(manifest, man)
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
    worst = {"commit_gib": 0.0, "available_gib": float("inf")}
    while p.poll() is None:
        low = min(low, free_gib(plan.root()))
        m = machine_memory()
        if m:
            worst["commit_gib"] = max(worst["commit_gib"], m["commit_gib"])
            worst["available_gib"] = min(worst["available_gib"], m["available_gib"])
        reason = (f"free space fell below the reserve" if low < plan.reserve_gib else
                  "machine commit charge exceeded its limit" if m and m["commit_gib"] > plan.commit_fraction_max * m["commit_limit_gib"] else
                  "available memory fell below its limit" if m and m["available_gib"] < plan.available_gib_min else None)
        if reason:
            p.kill()
            p.wait()
            err = StorageError if "space" in reason else MemoryError
            raise err(f"{reason} while encoding batch {batch[0][0]}; encoder stopped, partial output kept")
        clock.sleep(0.5)
    if p.returncode != 0:
        raise IntegrityError(f"encoder failed ({p.returncode}) for batch {batch[0][0]}")
    encode_s, memory = clock.perf_counter() - began, process_memory(p._handle)
    frames = count_frames(partial)
    if frames != n:
        raise IntegrityError(f"batch {batch[0][0]} encoded {frames} frames, expected {n}")
    content = check_delivery(plan, batch, partial) if plan.delivery_check else {"checked": False}
    if content.get("problems"):
        raise IntegrityError(f"batch {batch[0][0]} failed its content check: {content['problems'][:3]}")
    partial.replace(out)
    lst.unlink(missing_ok=True)
    rec = {"segments": [list(s) for s in batch], "frames": n, "digest": cfg.digest(), "crf": plan.crf, "gop": plan.gop_frames,
           "command": cmd, "encode_s": encode_s, "encoder_memory": memory, "machine_worst": worst, "content": content,
           "check_s": clock.perf_counter() - began - encode_s, "bytes": out.stat().st_size, "sha256": file_sha256(out), "free_gib_min": low}
    write_json_atomic(record, rec)
    log(f"batch {batch[0][0]}-{batch[-1][1]}: {n} frames, {rec['bytes'] / 1e6:.0f} MB, {rec['encode_s']:.0f} s")
    if plan.retention == "bounded":
        if not content.get("checked") or not verify_batch(plan, batch)[0]:
            log(f"batch {batch[0][0]}: masters kept (bounded retention needs a content-checked, verified delivery)")
            return rec
        for seg in batch:
            for kind in ("mkv",):
                plan.seg_path(seg, kind).unlink(missing_ok=True)
            m = read_json(plan.seg_path(seg, "json")) or {}
            m["master_deleted_after_batch"] = out.name
            write_json_atomic(plan.seg_path(seg, "json"), m)
    return rec


def check_delivery(plan: Plan, batch, path: Path) -> dict:
    """Decode the delivery and its masters in step: per-frame luma error (10-bit codes, every second pixel and row) and
    the SHA-256 of every decoded delivery frame (native 4:2:0 10-bit), recorded for later content checks."""
    cfg = plan.config()
    w, h = cfg.width, cfg.height
    lum = np.array([0.2126, 0.7152, 0.0722], np.float32)
    rgb = ffmpeg_frames(["-i", str(path), "-vf", "scale=in_color_matrix=bt709:in_range=tv:in_chroma_loc=left", "-pix_fmt", "gbrp10le"], w * h * 6)
    yuv = ffmpeg_frames(["-i", str(path), "-pix_fmt", "yuv420p10le"], w * h * 3)
    rms, p999, hashes, problems = [], [], [], []
    masters = (buf for seg in batch for buf in decoded_frames(plan.seg_path(seg, "mkv"), w, h))
    try:
        for k, ref in enumerate(masters):
            got, raw = next(rgb, None), next(yuv, None)
            if got is None or raw is None:
                problems.append(f"delivery ends at frame {k}")
                break
            hashes.append(hashlib.sha256(raw).hexdigest())
            a = np.frombuffer(ref, np.uint16).reshape(3, h, w)[:, ::2, ::2].astype(np.float32)   # G, B, R planes
            b = np.frombuffer(got, np.uint16).reshape(3, h, w)[:, ::2, ::2].astype(np.float32)
            e = np.abs(lum[1] * (b[0] - a[0]) + lum[2] * (b[1] - a[1]) + lum[0] * (b[2] - a[2]))
            rms.append(float(np.sqrt((e ** 2).mean())))
            p999.append(float(np.percentile(e, 99.9)))
            if rms[-1] > plan.delivery_rms_max or p999[-1] > plan.delivery_p999_max:
                problems.append(f"frame {batch[0][0] + k}: rms {rms[-1]:.2f}, p99.9 {p999[-1]:.1f} codes")
        if not problems and (next(rgb, None) is not None or next(yuv, None) is not None):
            problems.append("delivery has more frames than its masters")
    finally:
        rgb.close()
        yuv.close()
    n = batch[-1][1] - batch[0][0]
    if len(rms) != n and not problems:
        problems.append(f"compared {len(rms)} frames, expected {n}")
    return {"checked": True, "frames": len(rms), "luma_rms": rms, "luma_p999": p999, "rms_max": max(rms, default=None),
            "decoded_sha256": hashes, "problems": problems}


def count_frames(path: Path) -> int:
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets",
                        "-of", "csv=p=0", str(path)], capture_output=True, text=True)
    try:
        return int(r.stdout.strip())
    except ValueError:
        return -1


def verify_batch(plan: Plan, batch, deep: bool = False) -> tuple[bool, str]:
    """The delivery file against its record (SHA-256 of the bytes); deep=True also decodes it and compares every frame's
    SHA-256 with the content check's record (independent of the masters, which bounded retention may have deleted)."""
    out, rec = plan.batch_path(batch, "mp4"), read_json(plan.batch_path(batch, "json"))
    if not out.exists() or rec is None:
        return False, "missing"
    if rec.get("digest") != plan.config().digest() or rec.get("segments") != [list(s) for s in batch]:
        return False, "record differs from the plan"
    if plan.delivery_check and not (rec.get("content") or {}).get("checked"):
        return False, "delivery was never content-checked"
    if file_sha256(out) != rec.get("sha256"):
        return False, "file differs from its record"
    if deep and (rec.get("content") or {}).get("decoded_sha256"):
        cfg = plan.config()
        size = cfg.width * cfg.height * 3
        k = 0
        frames = ffmpeg_frames(["-i", str(out), "-pix_fmt", "yuv420p10le"], size)
        try:
            for buf in frames:
                if k >= len(rec["content"]["decoded_sha256"]) or hashlib.sha256(buf).hexdigest() != rec["content"]["decoded_sha256"][k]:
                    return False, f"decoded frame {k} differs from its record"
                k += 1
        finally:
            frames.close()
        if k != rec["frames"]:
            return False, f"decodes to {k} frames, expected {rec['frames']}"
        return True, "verified (decoded)"
    return True, "verified"


def assemble(plan: Plan, audio: str | None = None, log=print) -> dict:
    from . import media
    cfg = plan.config()
    batches = plan.batches()
    for b in batches:
        ok, why = verify_batch(plan, b)
        if not ok:
            raise IntegrityError(f"batch {b[0][0]}: {why}")
    began = clock.perf_counter()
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
    report["assemble_s"] = clock.perf_counter() - began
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
    """deep=False: manifests only (no decoding, no file hashing); deep=True: every master and delivery decoded and compared."""
    segs = {f"{a}-{b}": verify_segment(plan, (a, b), deep=deep) for a, b in plan.segments()}
    batches = {f"{b[0][0]}-{b[-1][1]}": verify_batch(plan, b, deep=deep) for b in plan.batches()}
    partials = [p.name for p in plan.root().rglob("*.partial*")] if plan.root().exists() else []
    return {"segments": segs, "batches": batches, "partials": partials, "free_gib": free_gib(plan.root())}


def run(plan: Plan, log=print, keep_renderer: bool = True, stop_after: str | None = None) -> dict:
    """Render what is missing, encode what is missing, assemble. Each stage resumes from verified outputs only."""
    plan.root().mkdir(parents=True, exist_ok=True)
    write_json_atomic(plan.root() / "plan.json", asdict(plan))
    prov_path = plan.root() / "provenance.json"
    # JOURNEY-01/02: hashes alone cannot bring a modified source back, so every run keeps a complete, verified source snapshot;
    # a run resumed with other sources adds its own and the earlier ones stay listed.
    from . import source_snapshot
    earlier = (read_json(prov_path) or {}).get("source_snapshots", [])
    snapshot = source_snapshot.write(plan.root(), asdict(plan.config()))
    snapshots = [x for x in earlier if x["tree_sha256"] != snapshot["tree_sha256"]] + [snapshot]
    write_json_atomic(prov_path, dict(provenance(plan), source_snapshots=snapshots))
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
                    write_json_atomic(prov_path, dict(provenance(plan, renderer), source_snapshots=snapshots))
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
