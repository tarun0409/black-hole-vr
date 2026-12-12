"""Video encoding and spherical metadata for offline renders (DISK-01/10).

FFmpeg and FFprobe are external tools found on PATH. Encoders were verified by test
encodes on this machine: libx265 (HEVC Main) and libx264 (High) encode 7680x3840; the
NVENC encoders of the installed FFmpeg build require NVIDIA driver 610 or later and were
unavailable with driver 576.28, and hevc_mf rejected 8K.

Monoscopic equirectangular files carry both spherical metadata versions:
* V2 (`st3d`, `sv3d` with `equi`) in the sample entry, written by FFmpeg's MP4 muxer when
  the stream carries spherical side data and `-strict unofficial` is given;
* V1 (Google Spherical Video XML in a `uuid` box) in the track, which older tools read.
"""

from __future__ import annotations

import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile
from uuid import UUID

SPHERICAL_V1_UUID = UUID("ffcc8263-f855-4a93-8814-587a02521fdd")
SPHERICAL_V1_XML = (b'<rdf:SphericalVideo xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#" '
                    b'xmlns:GSpherical="http://ns.google.com/videos/1.0/spherical/">'
                    b'<GSpherical:Spherical>true</GSpherical:Spherical><GSpherical:Stitched>true</GSpherical:Stitched>'
                    b'<GSpherical:StitchingSoftware>Cosmic Engine</GSpherical:StitchingSoftware>'
                    b'<GSpherical:ProjectionType>equirectangular</GSpherical:ProjectionType>'
                    b'<GSpherical:StereoMode>mono</GSpherical:StereoMode></rdf:SphericalVideo>')
CODECS = {
    # name: (encoder, arguments)
    "hevc-master": ("libx265", ["-preset", "medium", "-crf", "16", "-tag:v", "hvc1",
                                "-x265-params", "log-level=error"]),
    "h264-preview": ("libx264", ["-preset", "medium", "-crf", "18", "-profile:v", "high"]),
    # CINEMA-01/01: 10-bit HEVC (Main 10) for uint16 frames.
    "hevc-master10": ("libx265", ["-preset", "medium", "-crf", "16", "-profile:v", "main10", "-tag:v", "hvc1", "-x265-params", "log-level=error"]),
    # CINEMA-01/03: the same with less look-ahead: 6.8 instead of 10.7 GiB for 8K (docs/BENCHMARKS.md), for a 16 GB computer.
    "hevc-light10": ("libx265", ["-preset", "medium", "-crf", "16", "-profile:v", "main10", "-tag:v", "hvc1",
                                 "-x265-params", "log-level=error:frame-threads=1:rc-lookahead=8:bframes=3"]),
    # Near-transparent H.264 for review comparisons on a monitor (as in iterations 06-09).
    "h264-review": ("libx264", ["-preset", "slow", "-crf", "14", "-profile:v", "high"]),
}


def _atoms(data: bytes):
    position = 0
    while position < len(data):
        size, kind = struct.unpack_from(">I4s", data, position)
        if size < 8 or position + size > len(data):
            raise ValueError("Unexpected MP4 atom size")
        yield kind, data[position:position + size]
        position += size


def _box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


def inject_spherical_v1(src: Path, dst: Path) -> None:
    """Append a V1 spherical `uuid` box to the single video track (moov is rewritten at the end)."""
    marker = _box(b"uuid", SPHERICAL_V1_UUID.bytes + SPHERICAL_V1_XML)
    out, movie = bytearray(), None
    for kind, atom in _atoms(Path(src).read_bytes()):
        if kind == b"moov":
            children = list(_atoms(atom[8:]))
            if sum(k == b"trak" for k, _ in children) != 1:
                raise ValueError("Expected one track")
            movie = _box(kind, b"".join(_box(k, v[8:] + marker) if k == b"trak" else v for k, v in children))
            out.extend(_box(b"free", bytes(len(atom) - 8)))
        else:
            out.extend(atom)
    if movie is None:
        raise ValueError("Missing moov")
    Path(dst).write_bytes(bytes(out) + movie)


def make_spherical(src: Path, dst: Path) -> None:
    """Tag a monoscopic equirectangular MP4 with V2 and V1 spherical metadata."""
    with tempfile.TemporaryDirectory() as folder:
        v1, v2 = Path(folder) / "v1.mp4", Path(folder) / "v2.mp4"
        inject_spherical_v1(src, v1)
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(v1), "-c", "copy",
                        "-strict", "unofficial", str(v2)], check=True)
        inject_spherical_v1(v2, dst)


def _output_arguments(codec: str, fps: float, scale: tuple[int, int] | None, transfer: str = "bt709") -> list[str]:
    """Encoder, BT.709 limited-range 4:2:0 conversion of the sRGB-encoded frames, and colour tags."""
    encoder, arguments = CODECS[codec]
    size = f"{scale[0]}:{scale[1]}:flags=lanczos:" if scale else ""
    # setparams labels the frames themselves: FFmpeg 9 lets frame properties override -color_* options.
    tags = f"setparams=color_primaries=bt709:color_trc={transfer}:colorspace=bt709:range=tv"       # transfer: delivery.DELIVERY[...].tag
    return ["-vf", f"scale={size}out_color_matrix=bt709:out_range=tv,{tags}", "-c:v", encoder, *arguments,
            "-pix_fmt", "yuv420p10le" if codec.endswith("10") else "yuv420p", "-r", str(fps)]


def _partial(out: Path) -> Path:
    return Path(out).with_name(Path(out).stem + ".partial.mp4")


def _finish(target: Path, out: Path, spherical: bool) -> None:
    if spherical:
        make_spherical(target, Path(out))
        target.unlink()
    else:
        target.replace(out)


def encode(frames: Path, out: Path, fps: float, codec: str = "hevc-master", scale: tuple[int, int] | None = None,
           start_number: int = 0, spherical: bool = False) -> dict:
    """Encode frame_%06d.png from `frames` into `out`; returns the FFmpeg command and wall time."""
    import time

    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps),
               "-start_number", str(start_number), "-i", str(Path(frames) / "frame_%06d.png")]
    target = _partial(out)
    command += _output_arguments(codec, fps, scale) + [str(target)]
    began = time.perf_counter()
    subprocess.run(command, check=True)
    seconds = time.perf_counter() - began
    _finish(target, Path(out), spherical)
    return {"command": command, "encode_seconds": seconds}


class Encoder:
    """Streams RGB8 frames to FFmpeg through a pipe (no intermediate image files).

    The output is written to `<name>.partial.mp4` and renamed (or spherically tagged) only
    when `close()` succeeds, so an interrupted segment never leaves a valid-looking file."""

    def __init__(self, out: Path, size: tuple[int, int], fps: float, codec: str = "hevc-master",
                 scale: tuple[int, int] | None = None, spherical: bool = False, transfer: str = "bt709"):
        self.out, self.spherical, self.size = Path(out), spherical, tuple(size)
        self.target = _partial(self.out)
        self.dtype = "uint16" if codec.endswith("10") else "uint8"
        self.command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb48le" if codec.endswith("10") else "rgb24",
                        "-s", f"{size[0]}x{size[1]}", "-framerate", str(fps), "-i", "-"]
        self.command += _output_arguments(codec, fps, scale, transfer) + [str(self.target)]
        self.process = subprocess.Popen(self.command, stdin=subprocess.PIPE)
        self.frames, self.blocked_s = 0, 0.0

    def write(self, rgb) -> float:
        """Send one top-down RGB8 frame; returns the seconds spent blocked on the encoder."""
        import time

        import numpy as np

        if rgb.shape != (self.size[1], self.size[0], 3) or rgb.dtype != np.dtype(self.dtype):
            raise ValueError("Frame does not match the encoder's size or format")
        if self.dtype == "uint16":
            # CINEMA-01/02: FFmpeg's scaler takes 65,280 (255 x 256), not 65,535, as full scale for 16-bit RGB; sent as
            # they are, full-range values come out 0.4% too bright (a whole 8-bit code at white).
            rgb = np.round(rgb * (65280.0 / 65535.0)).astype(np.uint16)
        began = time.perf_counter()
        self.process.stdin.write(memoryview(np.ascontiguousarray(rgb)).cast("B"))
        waited = time.perf_counter() - began
        self.blocked_s += waited
        self.frames += 1
        return waited

    def close(self) -> dict:
        import time

        began = time.perf_counter()
        self.process.stdin.close()
        if self.process.wait() != 0:
            raise RuntimeError(f"FFmpeg failed with exit code {self.process.returncode}")
        drain = time.perf_counter() - began
        began = time.perf_counter()
        _finish(self.target, self.out, self.spherical)
        return {"command": self.command, "frames": self.frames, "blocked_s": self.blocked_s, "drain_s": drain,
                "tag_s": time.perf_counter() - began}

    def abort(self) -> None:
        if self.process.poll() is None:
            self.process.stdin.close()
            self.process.kill()
            self.process.wait()
        self.target.unlink(missing_ok=True)


def write_png(path: Path, rgb, level: int = 1) -> None:
    """TEMPORAL-01/01: write a top-down RGB frame as PNG, 8-bit (uint8) or 16-bit (uint16; PIL cannot write 16-bit RGB).
    The file is written beside the target and renamed, so an interrupted write never leaves a valid-looking frame."""
    import zlib

    import numpy as np

    rgb = np.ascontiguousarray(rgb)
    if rgb.ndim != 3 or rgb.shape[2] != 3 or rgb.dtype not in (np.uint8, np.uint16):
        raise ValueError("write_png takes (h, w, 3) uint8 or uint16")
    h, w, _ = rgb.shape
    depth = 8 if rgb.dtype == np.uint8 else 16
    rows = rgb.astype(">u2") if depth == 16 else rgb
    raw = np.concatenate([np.zeros((h, 1), np.uint8), rows.view(np.uint8).reshape(h, -1)], axis=1)

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    body = (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, depth, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw.tobytes(), level)) + chunk(b"IEND", b""))
    path = Path(path)
    partial = path.with_name(path.name + ".partial")
    partial.write_bytes(body)
    partial.replace(path)


def probe(path: Path) -> dict:
    """FFprobe stream facts plus the spherical boxes found in the file."""
    result = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
                            check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    stream = data["streams"][0]
    boxes = []

    def walk(buffer: bytes, trail: str):
        for kind, atom in _atoms(buffer):
            name = kind.decode("latin1")
            here = f"{trail}/{name}"
            if name in ("st3d", "sv3d", "equi", "proj") or (name == "uuid" and atom[8:24] == SPHERICAL_V1_UUID.bytes):
                boxes.append(here)
            if name in ("moov", "trak", "mdia", "minf", "stbl", "sv3d", "proj"):
                walk(atom[8:], here)
            elif name == "stsd":
                walk(atom[16:], here)
            elif name in ("avc1", "hvc1", "hev1"):
                walk(atom[86:], here)
    try:
        walk(Path(path).read_bytes(), "")
    except ValueError:
        pass
    return {"codec": stream.get("codec_name"), "profile": stream.get("profile"), "level": stream.get("level"),
            "width": stream.get("width"), "height": stream.get("height"), "pix_fmt": stream.get("pix_fmt"),
            "frame_rate": stream.get("r_frame_rate"), "frames": stream.get("nb_frames"),
            "duration_s": float(data["format"].get("duration", 0.0)), "bit_rate": data["format"].get("bit_rate"),
            "codec_tag": stream.get("codec_tag_string"), "side_data": stream.get("side_data_list", []),
            "color": [stream.get(k) for k in ("color_range", "color_space", "color_primaries", "color_transfer")],
            "spherical_boxes": boxes, "size_bytes": Path(path).stat().st_size}


def available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
