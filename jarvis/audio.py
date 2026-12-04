from __future__ import annotations

import select
import sys
import time


class Microphone:
    """Terminal push-to-talk recorder. Audio stays in memory."""

    def __init__(self, sample_rate: int = 16_000, device: str | None = None,
                 max_seconds: int = 20):
        self.sample_rate = sample_rate
        self.device = device
        self.max_seconds = max_seconds

    def record(self):
        try:
            import numpy as np
            import sounddevice as sd
        except ImportError as exc:
            raise RuntimeError("Falta audio: instala las dependencias con `python -m pip install -r requirements.txt`.") from exc

        input("Pulsa Enter para empezar a hablar… ")
        print("Grabando. Pulsa Enter para terminar.")
        chunks = []
        stream = sd.InputStream(samplerate=self.sample_rate, channels=1,
                                dtype="float32", device=self.device,
                                callback=lambda data, frames, timing, status: chunks.append(data.copy()))
        stream.start()
        started = time.monotonic()
        try:
            while True:
                ready, _, _ = select.select([sys.stdin], [], [], 0.1)
                if ready:
                    sys.stdin.readline()
                    break
                if time.monotonic() - started >= self.max_seconds:
                    print("Límite de grabación alcanzado.")
                    break
        finally:
            stream.stop()
            stream.close()
        if not chunks:
            raise RuntimeError("No se capturó audio. Revisa el micrófono y sus permisos.")
        return np.concatenate(chunks, axis=0).reshape(-1)
