"""Deterministic MP4 writing through an FFmpeg pipe.

Frames are supplied by the caller at fixed simulation timestamps, so playback
rate and content never depend on wall-clock time. Output is H.264 (libx264,
yuv420p, CRF 14, preset slow) for broad player compatibility."""

import os
from pathlib import Path
import shutil
import subprocess

from PIL import Image


def ffmpeg_executable() -> str:
    found = shutil.which("ffmpeg")
    if found:
        return found
    packages = Path(os.environ.get("LOCALAPPDATA", "")) / "Microsoft/WinGet/Packages"
    for candidate in sorted(packages.glob("Gyan.FFmpeg*/**/bin/ffmpeg.exe")):
        return str(candidate)
    raise FileNotFoundError("FFmpeg not found on PATH or in the WinGet package directory")


class Mp4Writer:
    def __init__(self, path: Path, size: tuple[int, int], fps: int, crf: int = 14):
        width, height = size
        if width % 2 or height % 2:
            raise ValueError("H.264 yuv420p needs even frame dimensions")
        self.path, self.size, self.fps, self.frames = Path(path), size, fps, 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.process = subprocess.Popen(
            [ffmpeg_executable(), "-hide_banner", "-loglevel", "error", "-y",
             "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", str(fps), "-i", "-",
             "-an", "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
             "-movflags", "+faststart", str(self.path)],
            stdin=subprocess.PIPE)

    def write(self, image: Image.Image) -> None:
        if image.size != self.size:
            raise ValueError(f"frame {image.size} differs from video {self.size}")
        self.process.stdin.write(image.convert("RGB").tobytes())
        self.frames += 1

    def close(self) -> dict:
        self.process.stdin.close()
        if self.process.wait():
            raise RuntimeError(f"FFmpeg failed writing {self.path}")
        return {"file": self.path.name, "fps": self.fps, "frames": self.frames,
                "seconds": self.frames / self.fps, "size": list(self.size), "codec": "H.264 libx264 CRF 14 yuv420p"}

    def __enter__(self):
        return self

    def __exit__(self, kind, value, traceback):
        if kind is None:
            self.close()
        else:
            self.process.kill()
