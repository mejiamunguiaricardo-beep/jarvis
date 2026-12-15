"""Carga segura de claves permitidas desde el archivo ``.env`` de la raíz.

Solo se aceptan las claves de :data:`ALLOWED_KEYS`; el resto de líneas se
ignoran. Usa ``os.environ.setdefault`` (no pisa variables ya definidas) y
limpia comillas envolventes. Ningún valor se imprime ni se expone al
navegador.
"""
from __future__ import annotations

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

#: Claves que Jarvis acepta desde ``.env`` (lista blanca).
ALLOWED_KEYS = frozenset({
    # Identidad del asistente
    "JARVIS_CREATOR",
    # Modelos Ollama / servidor
    "FISH_API_KEY", "SEARXNG_URL", "OLLAMA_URL", "OLLAMA_MODEL",
    "JARVIS_FAST_MODEL", "JARVIS_RESEARCH_MODEL",
    "JARVIS_WHISPER_MODEL", "JARVIS_WHISPER_DEVICE", "JARVIS_WHISPER_COMPUTE", "JARVIS_WHISPER_PRELOAD",
    "FISH_TTS_MODEL", "FISH_TTS_VOICE_ID",
    "JARVIS_LANGUAGE", "JARVIS_OLLAMA_TIMEOUT", "JARVIS_OLLAMA_KEEP_ALIVE",
    "JARVIS_NUM_PREDICT", "JARVIS_NUM_CTX",
    # Jarvis Agente
    "JARVIS_AGENT_MODEL", "JARVIS_AGENT_MAX_STEPS",
    # Memoria local
    "JARVIS_EMBED_MODEL", "JARVIS_EMBED", "JARVIS_MEMORY_MAX", "JARVIS_MEMORY_RECALL",
    # Voz
    "JARVIS_TTS", "JARVIS_TTS_VOICE", "PIPER_VOICE", "PIPER_BIN", "ESPEAK_BIN",
    "KOKORO_URL", "KOKORO_VOICE",
    "TECTONIC_BIN", "GNUPLOT_BIN", "MAXIMA_BIN", "JARVIS_PLOT_ENGINE",
    # Búsqueda web (SearXNG local + respaldo cloud opcional)
    "JARVIS_SEARCH", "TAVILY_API_KEY", "BRAVE_API_KEY",
})


def load_local_env(root: Path | None = None, keys: set[str] | None = None) -> None:
    """Carga en ``os.environ`` las claves permitidas de ``<root>/.env``.

    ``keys`` limita la carga a un subconjunto de ``ALLOWED_KEYS``; útil para
    procesos que solo necesitan una clave (p. ej. la CLI por voz).
    """
    env_file = Path(root or PROJECT_ROOT) / ".env"
    if not env_file.exists():
        return
    allowed = ALLOWED_KEYS if keys is None else ALLOWED_KEYS & set(keys)
    for line in env_file.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key in allowed:
            os.environ.setdefault(key, value.strip().strip("\"'"))
