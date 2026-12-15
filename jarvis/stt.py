import threading


class FasterWhisperSTT:
    def __init__(self, model_name="base", device="cpu", compute_type="int8", language="es"):
        self.model_name, self.device = model_name, device
        self.compute_type, self.language = compute_type, language
        self._model = None
        self._lock = threading.Lock()

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def _load_model(self):
        if self._model is not None:
            return self._model
        try:
            import av

            # Faster-Whisper 1.2.1 still passes metadata_errors to av.open,
            # which PyAV 19 removed. Keep this compatibility shim local to Jarvis.
            if int(av.__version__.split(".", 1)[0]) >= 19 and not getattr(av.open, "_jarvis_compat", False):
                original_open = av.open

                def compatible_open(*args, **kwargs):
                    kwargs.pop("metadata_errors", None)
                    return original_open(*args, **kwargs)

                compatible_open._jarvis_compat = True
                av.open = compatible_open

            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise RuntimeError("Falta Faster-Whisper o PyAV; instala requirements.txt.") from exc
        print(f"Cargando Whisper ({self.model_name}); la primera vez puede descargar el modelo…", flush=True)
        self._model = WhisperModel(self.model_name, device=self.device,
                                   compute_type=self.compute_type)
        return self._model

    def warmup(self) -> bool:
        """Load the model now so the first transcription does not pay this cost."""
        with self._lock:
            self._load_model()
        return self.loaded

    def transcribe(self, audio):
        with self._lock:
            model = self._load_model()
        segments, _ = model.transcribe(audio, language=self.language, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()
