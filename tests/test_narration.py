from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest
import wave

from cosmic_engine.ambient import ambient_wave
from cosmic_engine.narration import CUES, active_cue, radio_wave


class NarrationTests(unittest.TestCase):
    def test_five_minute_schedule_leaves_horizon_silent(self):
        lengths = tuple(cue.caption_duration for cue in CUES)
        for index, second in enumerate((25, 100, 220, 248, 285)):
            self.assertEqual(active_cue(second, 300, lengths), (index, 0.0))
            self.assertIsNone(active_cue(second - 1, 300, lengths))
        self.assertIsNone(active_cue(240, 300, lengths))
        self.assertIsNone(active_cue(300, 300, lengths))
        self.assertIsNone(active_cue(240, 300, (45.0,) * 5))

    def test_radio_processing_is_repeatable_and_outputs_mono_pcm(self):
        with TemporaryDirectory() as directory:
            path = Path(directory, "source.wav")
            path.write_bytes(ambient_wave().getvalue())
            processed = radio_wave(path)
            self.assertEqual(processed.getvalue(), radio_wave(path).getvalue())
            with wave.open(processed, "rb") as audio:
                self.assertEqual(audio.getnchannels(), 1)
                self.assertEqual(audio.getsampwidth(), 2)
                self.assertEqual(audio.readframes(1), b"\0\0")
                audio.setpos(audio.getnframes() - 1)
                self.assertEqual(audio.readframes(1), b"\0\0")
                audio.rewind()
                samples = list(struct.iter_unpack("<h", audio.readframes(audio.getnframes())))
                self.assertLess(max(abs(sample) for sample, in samples), 16000)
                static_window = samples[audio.getframerate() // 100:audio.getframerate() // 20]
                self.assertGreater(max(abs(sample) for sample, in static_window), 400)
