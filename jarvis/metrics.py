"""Contadores locales de uso para el panel de métricas de Jarvis.

Guarda un JSON pequeño en `.jarvis-metrics.json` (0600, escritura atómica).
No registra el contenido de las consultas ni datos personales: solo cuántas
acciones de cada tipo se completaron y una estimación de tiempo ahorrado.
"""
from __future__ import annotations

import json
import threading
import time
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
METRICS_FILE = PROJECT_ROOT / ".jarvis-metrics.json"
METRICS_LOCK = threading.Lock()

# Minutos conservadores que se estima ahorra cada acción frente a hacerla a mano.
ESTIMATED_MINUTES = {
    "consultas": 3,
    "documentos": 20,
    "analisis": 15,
    "plantillas": 10,
    "agente": 5,
    "voces": 1,
}
COUNTERS = tuple(ESTIMATED_MINUTES)
MAX_COUNTER = 1_000_000_000


class MetricsError(ValueError):
    """Error de validación de una métrica."""


def _empty() -> dict:
    now = time.time()
    return {
        "version": 1,
        "created": now,
        "updated": now,
        "counters": {kind: 0 for kind in COUNTERS},
    }


def _clean(raw: object) -> dict:
    data = _empty()
    if not isinstance(raw, dict):
        return data
    created = raw.get("created")
    if isinstance(created, (int, float)) and created > 0:
        data["created"] = float(created)
    updated = raw.get("updated")
    if isinstance(updated, (int, float)) and updated > 0:
        data["updated"] = float(updated)
    counters = raw.get("counters")
    if isinstance(counters, dict):
        for kind in COUNTERS:
            value = counters.get(kind)
            if isinstance(value, int) and not isinstance(value, bool):
                data["counters"][kind] = max(0, min(value, MAX_COUNTER))
    return data


def load_metrics() -> dict:
    """Lee el archivo; si está dañado o no existe, devuelve contadores en cero."""
    try:
        raw = json.loads(METRICS_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return _empty()
    return _clean(raw)


def _write(data: dict) -> None:
    temp_file = METRICS_FILE.with_suffix(".tmp")
    temp_file.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temp_file.chmod(0o600)
    temp_file.replace(METRICS_FILE)
    METRICS_FILE.chmod(0o600)


def record(kind: str, amount: int = 1) -> dict:
    """Suma una acción completada. Lanza MetricsError si el tipo no existe."""
    kind = str(kind or "").strip().lower()
    if kind not in ESTIMATED_MINUTES:
        raise MetricsError("Tipo de métrica no válido.")
    if not isinstance(amount, int) or isinstance(amount, bool) or not 1 <= amount <= 1000:
        raise MetricsError("La cantidad de la métrica no es válida.")
    with METRICS_LOCK:
        data = load_metrics()
        data["counters"][kind] = min(MAX_COUNTER, data["counters"][kind] + amount)
        data["updated"] = time.time()
        _write(data)
    return data


def reset_metrics() -> dict:
    with METRICS_LOCK:
        data = _empty()
        _write(data)
    return data


def summary() -> dict:
    """Resumen listo para el panel: contadores y tiempo estimado ahorrado."""
    data = load_metrics()
    counters = dict(data["counters"])
    minutes = sum(counters.get(kind, 0) * value for kind, value in ESTIMATED_MINUTES.items())
    return {
        "counters": counters,
        "total_actions": sum(counters.values()),
        "estimate": {
            "minutes": minutes,
            "hours": round(minutes / 60, 1),
            "minutes_per_action": dict(ESTIMATED_MINUTES),
        },
        "created": data["created"],
        "updated": data["updated"],
    }
