import sys
import types
import unittest
from unittest import mock

from jarvis.stt import FasterWhisperSTT


class _Segment:
    def __init__(self, text):
        self.text = text


class _FakeWhisperModel:
    instances = 0

    def __init__(self, model_name, device=None, compute_type=None):
        type(self).instances += 1
        self.model_name = model_name
        self.device = device
        self.compute_type = compute_type
        self.calls = []

    def transcribe(self, audio, language=None, vad_filter=None):
        self.calls.append({"audio": audio, "language": language, "vad_filter": vad_filter})
        return iter([_Segment(" Hola "), _Segment("mundo ")]), None


class FasterWhisperSTTTest(unittest.TestCase):
    def setUp(self):
        _FakeWhisperModel.instances = 0

    def _stt_with_fake_modules(self):
        av = types.ModuleType("av")
        av.__version__ = "18.0.0"
        av.open = object()
        faster_whisper = types.ModuleType("faster_whisper")
        faster_whisper.WhisperModel = _FakeWhisperModel
        return mock.patch.dict(sys.modules, {"av": av, "faster_whisper": faster_whisper})

    def test_warmup_loads_model_once(self):
        stt = FasterWhisperSTT("base", device="cpu", compute_type="int8", language="es")
        self.assertFalse(stt.loaded)
        with self._stt_with_fake_modules():
            self.assertTrue(stt.warmup())
            self.assertTrue(stt.warmup())
        self.assertTrue(stt.loaded)
        self.assertEqual(_FakeWhisperModel.instances, 1)

    def test_transcribe_uses_preloaded_model(self):
        stt = FasterWhisperSTT("base", device="cpu", compute_type="int8", language="es")
        with self._stt_with_fake_modules():
            stt.warmup()
            self.assertEqual(stt.transcribe("audio.wav"), "Hola mundo")
        self.assertEqual(_FakeWhisperModel.instances, 1)
        self.assertEqual(stt._model.calls, [
            {"audio": "audio.wav", "language": "es", "vad_filter": True},
        ])


if __name__ == "__main__":
    unittest.main()
