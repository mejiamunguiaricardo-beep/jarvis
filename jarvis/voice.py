"""Voz local (Piper o espeak-ng) sin depender de la nube.

Genera WAV en memoria para que la web pueda reproducirlo. Si Piper no está
disponible, se puede usar espeak-ng. Fish Audio sigue siendo opcional.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
VOICE_DIRS = (
    Path.home() / ".local" / "share" / "jarvis" / "piper" / "voices",
    Path.home() / ".local" / "share" / "piper" / "voices",
    PROJECT_ROOT / "voices",
)
DEFAULT_VOICE = "es_ES-davefx-medium.onnx"


def piper_binary() -> str | None:
    """Busca el ejecutable de Piper (venv, instalación local o PATH)."""
    explicit = os.getenv("PIPER_BIN")
    if explicit and Path(explicit).is_file():
        return explicit
    # Instalado con `pip install piper-tts` en el mismo venv que Jarvis.
    sibling = Path(sys.executable).with_name("piper")
    if sibling.is_file():
        return str(sibling)
    local = Path.home() / ".local" / "share" / "jarvis" / "piper" / "piper"
    if local.is_file():
        return str(local)
    return shutil.which("piper")


def piper_voice() -> str | None:
    """Devuelve la voz .onnx configurada o la primera disponible."""
    explicit = os.getenv("PIPER_VOICE")
    if explicit and Path(explicit).is_file():
        return explicit
    for folder in VOICE_DIRS:
        candidate = folder / DEFAULT_VOICE
        if candidate.is_file():
            return str(candidate)
    for folder in VOICE_DIRS:
        if folder.is_dir():
            for candidate in sorted(folder.glob("*.onnx")):
                return str(candidate)
    return None


def espeak_binary() -> str | None:
    explicit = os.getenv("ESPEAK_BIN")
    if explicit and Path(explicit).is_file():
        return explicit
    return shutil.which("espeak-ng") or shutil.which("espeak")


def _read_and_delete(path: str) -> bytes:
    try:
        data = Path(path).read_bytes()
    finally:
        Path(path).unlink(missing_ok=True)
    if not data:
        raise RuntimeError("El motor de voz no generó audio.")
    return data


def piper_wav(text: str, *, voice: str | None = None, binary: str | None = None) -> bytes:
    """Sintetiza texto con Piper y devuelve los bytes de un WAV."""
    binary = binary or piper_binary()
    voice = voice or piper_voice()
    if not binary or not voice:
        raise RuntimeError("Piper no está instalado o falta la voz .onnx (PIPER_VOICE).")
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
        output = handle.name
    try:
        process = subprocess.run(
            [binary, "--model", voice, "--output_file", output],
            input=text,
            text=True,
            capture_output=True,
            timeout=120,
            check=False,
        )
        if process.returncode != 0:
            detail = (process.stderr or process.stdout or "").strip().splitlines()
            raise RuntimeError(detail[-1][:200] if detail else "Piper falló.")
        return _read_and_delete(output)
    finally:
        Path(output).unlink(missing_ok=True)


def espeak_wav(text: str, *, voice: str | None = None, binary: str | None = None) -> bytes:
    """Sintetiza texto con espeak-ng y devuelve los bytes de un WAV."""
    binary = binary or espeak_binary()
    if not binary:
        raise RuntimeError("espeak-ng no está instalado.")
    voice = voice or os.getenv("JARVIS_TTS_VOICE") or "es"
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as handle:
        output = handle.name
    try:
        process = subprocess.run(
            [binary, "-v", voice, "-w", output, text],
            capture_output=True,
            timeout=60,
            check=False,
        )
        if process.returncode != 0:
            detail = (process.stderr or b"").decode("utf-8", "replace").strip().splitlines()
            raise RuntimeError(detail[-1][:200] if detail else "espeak-ng falló.")
        return _read_and_delete(output)
    finally:
        Path(output).unlink(missing_ok=True)


def local_wav(text: str, engine: str | None = None, voice: str | None = None) -> bytes:
    """Genera audio local. `auto` prefiere Piper y cae a espeak-ng."""
    engine = (engine or os.getenv("JARVIS_TTS") or "auto").strip().lower()
    if engine in {"piper", "auto"} and piper_binary() and (voice or piper_voice()):
        try:
            return piper_wav(text, voice=voice)
        except (OSError, RuntimeError, subprocess.SubprocessError):
            if engine == "piper":
                raise
    if engine in {"espeak", "auto"}:
        return espeak_wav(text, voice=voice)
    raise RuntimeError("No hay motor de voz local disponible (instala Piper o espeak-ng).")


def local_status() -> dict:
    """Resumen sin secretos para /api/health y la interfaz."""
    binary = piper_binary()
    voice = piper_voice()
    espeak = espeak_binary()
    engine = os.getenv("JARVIS_TTS", "auto").strip().lower()
    return {
        "piper": bool(binary and voice),
        "espeak": bool(espeak),
        "engine": engine,
        "voice": Path(voice).name if voice else None,
    }
