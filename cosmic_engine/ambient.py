from array import array
from io import BytesIO
from math import sin, tau
import sys
import wave


LOOP_SECONDS = 12
SAMPLE_RATE = 24_000


def ambient_wave() -> BytesIO:
    """Generate a seamless mono loop from integer cycles per loop."""
    count = LOOP_SECONDS * SAMPLE_RATE
    pcm = array("h")
    for index in range(count):
        phase = tau * index / count
        envelope = 0.82 + 0.12 * sin(phase) + 0.06 * sin(2.0 * phase + 0.8)
        drone = 0.24 * sin(528 * phase) + 0.18 * sin(660 * phase + 0.3 * sin(phase))
        body = 0.23 * sin(1584 * phase + 0.25 * sin(phase)) + 0.19 * sin(2640 * phase + 0.45 * sin(2 * phase))
        upper = 0.11 * sin(3960 * phase + 0.3 * sin(phase)) + 0.05 * sin(5281 * phase)
        pcm.append(round(32767 * 0.36 * envelope * (drone + body + upper)))
    if sys.byteorder != "little":
        pcm.byteswap()
    stream = BytesIO()
    with wave.open(stream, "wb") as writer:
        writer.setparams((1, 2, SAMPLE_RATE, 0, "NONE", "not compressed"))
        writer.writeframes(pcm.tobytes())
    stream.seek(0)
    return stream


class AmbientScore:
    """A head-centered bed and a quieter camera-relative mono accent."""

    def __init__(self, volume: float):
        import pyglet
        from pyglet.media import Player, get_audio_driver
        from pyglet.media.codecs.wave import WaveDecoder

        self.dispatch_events = pyglet.app.platform_event_loop.dispatch_posted_events
        driver = get_audio_driver()
        self.driver = type(driver).__name__ if driver is not None else "unavailable"
        self.volume = volume
        source = WaveDecoder().decode("infall.wav", ambient_wave(), streaming=False)
        self.bed, self.accent = Player(), Player()
        for player in (self.bed, self.accent):
            player.loop = True
            player.queue(source)
        self.accent.pitch = 1.5
        self.accent.min_distance = 1.0

    def update(self, progress: float, envelope: float, direction: tuple[float, float, float], playing: bool) -> None:
        self.dispatch_events()
        gain = self.volume * envelope
        self.bed.volume = gain * (0.66 + 0.12 * progress)
        self.accent.volume = gain * (0.17 + 0.11 * progress)
        self.accent.position = direction
        for player in (self.bed, self.accent):
            if playing and not player.playing:
                player.play()
            elif not playing and player.playing:
                player.pause()

    def close(self) -> None:
        self.bed.delete()
        self.accent.delete()
