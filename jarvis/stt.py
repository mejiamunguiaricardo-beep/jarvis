class FasterWhisperSTT:
    def __init__(self, model_name="base", device="cpu", compute_type="int8", language="es"):
        self.model_name, self.device = model_name, device
        self.compute_type, self.language = compute_type, language
        self._model = None

    def transcribe(self, audio):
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
        if self._model is None:
            print(f"Cargando Whisper ({self.model_name}); la primera vez puede descargar el modelo…")
            self._model = WhisperModel(self.model_name, device=self.device,
                                       compute_type=self.compute_type)
        segments, _ = self._model.transcribe(audio, language=self.language, vad_filter=True)
        return " ".join(segment.text.strip() for segment in segments).strip()
