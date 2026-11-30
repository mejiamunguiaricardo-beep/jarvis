from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Config:
    audio_device: str | None = os.getenv("JARVIS_AUDIO_DEVICE") or None
    sample_rate: int = int(os.getenv("JARVIS_SAMPLE_RATE", "16000"))
    max_record_seconds: int = int(os.getenv("JARVIS_MAX_RECORD_SECONDS", "20"))
    whisper_model: str = os.getenv("JARVIS_WHISPER_MODEL", "base")
    whisper_device: str = os.getenv("JARVIS_WHISPER_DEVICE", "cpu")
    whisper_compute_type: str = os.getenv("JARVIS_WHISPER_COMPUTE", "int8")
    ollama_url: str = os.getenv("OLLAMA_URL", "http://localhost:11434")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "llama3.2:3b")
    tts_engine: str = os.getenv("JARVIS_TTS", "auto")  # auto, piper, espeak, off
    tts_voice: str = os.getenv("JARVIS_TTS_VOICE", "es")
    piper_voice: str = os.getenv("PIPER_VOICE", "")
    language: str = os.getenv("JARVIS_LANGUAGE", "es")
