"""TTS para la CLI. Usa Piper/espeak-ng local y reproduce el WAV."""
from __future__ import annotations

import io
import shutil
import subprocess
import tempfile
import wave
from pathlib import Path

from .voice import local_wav


def play_wav(data: bytes) -> None:
    """Reproduce un WAV; usa sounddevice y cae a ffplay/aplay."""
    try:
        import numpy as np
        import sounddevice as sd

        with wave.open(io.BytesIO(data)) as handle:
            channels = handle.getnchannels()
            width = handle.getsampwidth()
            rate = handle.getframerate()
            frames = handle.readframes(handle.getnframes())
        dtype = {1: np.int8, 2: np.int16, 4: np.int32}.get(width)
        if dtype is None:
            raise RuntimeError("Formato WAV no soportado.")
        audio = np.frombuffer(frames, dtype=dtype).astype(np.float32) / float(2 ** (8 * width - 1))
        if channels > 1:
            audio = audio.reshape(-1, channels)
        sd.play(audio, rate, blocking=True)
        return
    except Exception:  # noqa: BLE001 - probar reproductores del sistema
        pass
    for player, args in (("ffplay", ["-nodisp", "-autoexit", "-loglevel", "quiet"]),
                         ("aplay", ["-q"]), ("paplay", [])):
        binary = shutil.which(player)
        if not binary:
            continue
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
            handle.write(data)
            path = handle.name
        try:
            subprocess.run([binary, *args, path], check=False, timeout=120)
            return
        finally:
            Path(path).unlink(missing_ok=True)
    print("(No pude reproducir el audio: instala ffmpeg, aplay o usa el modo web.)")


class Speaker:
    def __init__(self, engine="auto", piper_voice="", voice="es"):
        self.engine = engine
        self.piper_voice = piper_voice
        self.voice = voice

    def speak(self, text: str) -> None:
        print(f"JARVIS: {text}")
        engine = (self.engine or "auto").strip().lower()
        if engine == "off":
            return
        if engine == "fish":
            print("(Fish Audio solo está disponible en la interfaz web; usa Piper o espeak-ng en la CLI.)")
            return
        if engine not in {"auto", "piper", "espeak"}:
            raise ValueError(f"Motor TTS desconocido: {engine}")
        try:
            voice = self.piper_voice if engine == "piper" else (self.voice if engine == "espeak" else None)
            data = local_wav(text, engine, voice=voice or None)
        except (OSError, RuntimeError) as exc:
            print(f"(Voz local no disponible: {exc})")
            return
        play_wav(data)
