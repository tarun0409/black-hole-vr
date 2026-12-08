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


def encode(frames: Path, out: Path, fps: float, codec: str = "hevc-master", scale: tuple[int, int] | None = None,
           start_number: int = 0, spherical: bool = False) -> dict:
    """Encode frame_%06d.png from `frames` into `out`; returns the FFmpeg command and wall time."""
    import time

    encoder, arguments = CODECS[codec]
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-framerate", str(fps),
               "-start_number", str(start_number), "-i", str(Path(frames) / "frame_%06d.png")]
    if scale:
        command += ["-vf", f"scale={scale[0]}:{scale[1]}:flags=lanczos"]
    target = Path(out).with_suffix(".untagged.mp4") if spherical else Path(out)
    command += ["-c:v", encoder, *arguments, "-pix_fmt", "yuv420p", "-r", str(fps), str(target)]
    began = time.perf_counter()
    subprocess.run(command, check=True)
    seconds = time.perf_counter() - began
    if spherical:
        make_spherical(target, Path(out))
        target.unlink()
    return {"command": command, "encode_seconds": seconds}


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
            "spherical_boxes": boxes, "size_bytes": Path(path).stat().st_size}


def available() -> bool:
    return shutil.which("ffmpeg") is not None and shutil.which("ffprobe") is not None
