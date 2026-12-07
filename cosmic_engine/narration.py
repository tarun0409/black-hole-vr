from array import array
from dataclasses import dataclass
from importlib.resources import files
from io import BytesIO
import json
from math import exp, sin, tanh, tau
from pathlib import Path
from random import Random
import subprocess
import sys
from tempfile import TemporaryDirectory
import wave

from .infall import APPROACH_FRACTION


TARGET_NAME = "Vesper"
TARGET_DESIGNATION = "CXOU J184732.9−312845"
SCRIPT_DURATION = 300.0


@dataclass(frozen=True)
class Cue:
    second: int
    text: str

    @property
    def caption_duration(self) -> float:
        return len(self.text.split()) / 2.6 + 1.0


CUES = (
    Cue(25, "Descent, Waypoint. Rao here. You’re lined up on Vesper. The gold band ahead is the disk."),
    Cue(100, "See the arc over the shadow? That’s the far side of Vesper’s disk. Its light is bending up into your view."),
    Cue(220, "I’ve queued two calls in your onboard recorder. After crossing, we won’t hear you back. Keep your eyes on the view. Your clock will mark the crossing."),
    Cue(248, "Rao, recorded cue. You’re past the mark. Look aft. Those stars are still outside. Their light can reach you here."),
    Cue(285, "If you’re still looking aft, pick two stars. Watch the space between them grow as you fall. That’s why the sky looks like it’s coming closer."),
)


def active_cue(video_time: float, duration: float, clip_lengths: tuple[float, ...]) -> tuple[int, float] | None:
    if video_time >= duration:
        return None
    for index, (cue, length) in enumerate(zip(CUES, clip_lengths, strict=True)):
        if cue.second < SCRIPT_DURATION * APPROACH_FRACTION <= video_time * SCRIPT_DURATION / duration:
            continue
        offset = video_time - cue.second * duration / SCRIPT_DURATION
        if 0.0 <= offset < length:
            return index, offset
    return None


def radio_wave(path: Path) -> BytesIO:
    """Compress and band-limit speech, then simulate a slightly unstable radio link."""
    with wave.open(str(path), "rb") as reader:
        rate = reader.getframerate()
        channels = reader.getnchannels()
        if channels not in (1, 2) or reader.getsampwidth() != 2 or rate < 8000:
            raise ValueError("Narration requires mono or stereo 16-bit PCM at 8 kHz or higher")
        samples = array("h", reader.readframes(reader.getnframes()))
    if sys.byteorder != "little":
        samples.byteswap()
    if channels == 2:
        samples = array("h", ((left + right) // 2 for left, right in zip(samples[::2], samples[1::2], strict=True)))
    if not samples or not any(samples):
        raise ValueError("Narration clip is silent")

    high_keep = exp(-tau * 330 / rate)
    low_keep = exp(-tau * 2600 / rate)
    attack = exp(-1.0 / (0.008 * rate))
    release = exp(-1.0 / (0.10 * rate))
    high, low, prior = 0.0, 0.0, 0.0
    level = 0.0
    threshold = 0.045
    filtered = []
    for sample in samples:
        normalized = sample / 32768
        high = high_keep * (high + normalized - prior)
        low = low_keep * low + (1.0 - low_keep) * high
        prior = normalized
        amplitude = abs(low)
        smoothing = attack if amplitude > level else release
        level = smoothing * level + (1.0 - smoothing) * amplitude
        gain = (threshold / max(level, threshold)) ** 0.72
        filtered.append(tanh(4.0 * gain * low))

    delay = round(rate * 0.038)
    padding = round(rate * 0.14)
    voice_gain = 13800 / max(0.01, max(map(abs, filtered)))
    noise = Random(65)
    next_fade = round(rate * (0.8 + noise.random()))
    fade_length = round(rate * 0.065)
    prior_noise = 0.0
    static = 0.0
    pcm = array("h")
    length = len(filtered) + 2 * padding
    for frame in range(length):
        index = frame - padding
        direct = filtered[index] if 0 <= index < len(filtered) else 0.0
        echo_index = index - delay
        echo = filtered[echo_index] if 0 <= echo_index < len(filtered) else 0.0
        edge = min(frame, length - 1 - frame)
        edge_time = edge / rate
        tick = 510 * sin(tau * 940 * edge_time) * exp(-edge_time / 0.013)
        white = noise.uniform(-1.0, 1.0)
        static = 0.42 * static + 0.58 * (white - 0.66 * prior_noise)
        prior_noise = white
        fade_age = index - next_fade
        disturbance = 0.0
        if 0 <= fade_age < fade_length:
            disturbance = sin(tau * fade_age / (2 * fade_length)) ** 2
        elif fade_age >= fade_length:
            next_fade = index + round(rate * noise.uniform(0.65, 2.1))
        flutter = 0.037 * sin(tau * 7.4 * index / rate)
        signal = voice_gain * (direct + 0.05 * echo) * (1.0 + flutter - 0.32 * disturbance)
        squelch = max(0.0, 1.0 - edge / padding)
        hiss = static * (280 + 1200 * squelch + 1480 * disturbance)
        edge_fade = min(1.0, edge / (0.008 * rate))
        pcm.append(round(edge_fade * (signal + tick + hiss)))

    if sys.byteorder != "little":
        pcm.byteswap()
    output = BytesIO()
    with wave.open(output, "wb") as writer:
        writer.setparams((1, 2, rate, 0, "NONE", "not compressed"))
        writer.writeframes(pcm.tobytes())
    output.seek(0)
    return output


def synthesize_calls() -> list[BytesIO]:
    if sys.platform != "win32":
        raise OSError("Windows speech engine unavailable")
    script = files("cosmic_engine").joinpath("synthesize_calls.ps1").read_text(encoding="utf-8")
    with TemporaryDirectory(prefix="cosmic-narration-") as directory:
        paths = [Path(directory, f"{i}.wav") for i in range(len(CUES))]
        payload = [{"path": str(path), "text": cue.text} for path, cue in zip(paths, CUES, strict=True)]
        result = subprocess.run(
            ["powershell.exe", "-NoProfile", "-NonInteractive", "-STA", "-Command", script],
            input=json.dumps(payload), capture_output=True, text=True, timeout=60,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
        if result.returncode:
            detail = result.stderr.strip() or "unknown error"
            raise OSError(f"Windows speech engine could not render a voice ({detail})")
        return [radio_wave(path) for path in paths]


class StationNarration:
    def __init__(self, speed: float, volume: float, recordings: Path | None = None):
        import pyglet

        self.dispatch_events = pyglet.app.platform_event_loop.dispatch_posted_events
        self.volume = volume
        self.player = None
        self.current_index = None
        self.sources = {}
        if speed == 1.0:
            try:
                from pyglet.media import get_audio_driver
                from pyglet.media.codecs.wave import WaveDecoder

                driver = get_audio_driver()
                if driver is None or type(driver).__name__ == "SilentDriver":
                    raise OSError("No active audio output")
                decoder = WaveDecoder()
                if recordings:
                    for index in range(len(CUES)):
                        path = recordings / f"rao-{index + 1}.wav"
                        if path.is_file():
                            try:
                                self.sources[index] = decoder.decode(path.name, radio_wave(path), streaming=False)
                            except (OSError, ValueError, wave.Error) as exc:
                                print(f"Waypoint caption for {path.name}: {exc}", flush=True)
                else:
                    self.sources = {
                        index: decoder.decode("waypoint.wav", stream, streaming=False)
                        for index, stream in enumerate(synthesize_calls())
                    }
                print(f"Waypoint narration ready: {len(self.sources)} voice clips; other calls use captions.", flush=True)
            except (OSError, ValueError, subprocess.TimeoutExpired, wave.Error) as exc:
                print(f"Waypoint narration captions enabled: {exc}", flush=True)
        else:
            print("Waypoint narration uses timed captions in accelerated preview.", flush=True)
        self.lengths = tuple(
            self.sources[index].duration if index in self.sources else cue.caption_duration
            for index, cue in enumerate(CUES)
        )

    def update(self, video_time: float, duration: float, paused: bool) -> str:
        self.dispatch_events()
        active = active_cue(video_time, duration, self.lengths)
        index, offset = active if active is not None else (None, 0.0)
        if index != self.current_index:
            self.close()
            self.current_index = index
            if index in self.sources:
                from pyglet.media import Player

                self.player = Player()
                self.player.volume = self.volume
                self.player.queue(self.sources[index])
                self.player.seek(offset)
        if self.player:
            if paused and self.player.playing:
                self.player.pause()
            elif not paused and not self.player.playing:
                self.player.play()
        return CUES[index].text if index is not None and index not in self.sources else ""

    def close(self) -> None:
        if self.player:
            self.player.delete()
            self.player = None
        self.current_index = None
