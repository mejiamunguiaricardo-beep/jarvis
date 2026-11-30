import logging
import time

from .audio import Microphone
from .config import Config
from .llm import OllamaChat
from .stt import FasterWhisperSTT
from .tts import Speaker


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = Config()
    mic = Microphone(cfg.sample_rate, cfg.audio_device, cfg.max_record_seconds)
    stt = FasterWhisperSTT(cfg.whisper_model, cfg.whisper_device,
                          cfg.whisper_compute_type, cfg.language)
    chat = OllamaChat(cfg.ollama_url, cfg.ollama_model)
    speaker = Speaker(cfg.tts_engine, cfg.piper_voice, cfg.tts_voice)
    print("Jarvis listo. Ctrl+C para salir. El audio se procesa localmente.")
    while True:
        try:
            audio = mic.record()
            started = time.perf_counter()
            transcript = stt.transcribe(audio)
            logging.info("STT %.2fs", time.perf_counter() - started)
            if not transcript:
                print("No detecté palabras; inténtalo de nuevo.")
                continue
            print(f"TÚ: {transcript}")
            if transcript.strip().lower() in {"salir", "terminar", "adiós", "adios"}:
                speaker.speak("Hasta luego.")
                return
            started = time.perf_counter()
            answer = chat.respond(transcript)
            logging.info("LLM %.2fs", time.perf_counter() - started)
            started = time.perf_counter()
            speaker.speak(answer)
            logging.info("TTS %.2fs", time.perf_counter() - started)
        except KeyboardInterrupt:
            print("\nJarvis detenido.")
            return
        except Exception as exc:
            logging.exception("Falló esta interacción: %s", exc)
