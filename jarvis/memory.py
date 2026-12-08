"""Memoria local con embeddings (Ollama y respaldo local sin dependencias).

Guarda recuerdos no secretos en `.jarvis-memory.json` (0600) y permite
recuperarlos por similitud semántica. Si Ollama no tiene un modelo de
embeddings, usa un vectorizador local de palabras y trigramas: sigue siendo
privado y funciona sin conexión.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MEMORY_FILE = PROJECT_ROOT / ".jarvis-memory.json"
HASH_DIM = 512
MEMORY_LOCK = threading.RLock()
_TOKEN_RE = re.compile(r"[0-9a-záéíóúüñ]+", re.UNICODE)
_OLLAMA_AVAILABLE: bool | None = None
_OLLAMA_CHECKED_AT = 0.0
_OLLAMA_FAILURE_TTL = 60.0


def _normalize(vector: list[float]) -> list[float]:
    norm = math.sqrt(sum(value * value for value in vector))
    if not norm:
        return vector
    return [value / norm for value in vector]


def hashing_embed(text: str, dim: int = HASH_DIM) -> list[float]:
    """Embedding determinista sin modelos: palabras + trigramas con hash."""
    vector = [0.0] * dim
    for word in _TOKEN_RE.findall((text or "").lower()):
        tokens = [(word, 1.0)]
        if len(word) >= 4:
            tokens.extend((word[index:index + 3], 0.5) for index in range(len(word) - 2))
        for token, weight in tokens:
            digest = hashlib.blake2b(token.encode("utf-8"), digest_size=8).digest()
            index = int.from_bytes(digest[:4], "big") % dim
            sign = 1.0 if digest[4] & 1 else -1.0
            vector[index] += sign * weight
    return _normalize(vector)


def _ollama_embedding(text: str, url: str, model: str, keep_alive: str) -> list[float]:
    base = url.rstrip("/")
    payloads = (
        ("/api/embed", {"model": model, "input": text, "keep_alive": keep_alive}, "embeddings"),
        ("/api/embeddings", {"model": model, "prompt": text, "keep_alive": keep_alive}, "embedding"),
    )
    last_error: Exception | None = None
    for path, payload, key in payloads:
        request = urllib.request.Request(
            base + path,
            data=json.dumps(payload).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                data = json.loads(response.read())
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            last_error = exc
            continue
        value = data.get(key)
        if isinstance(value, list) and value and isinstance(value[0], list):
            value = value[0]
        if isinstance(value, list) and value and all(isinstance(item, (int, float)) for item in value):
            return [float(item) for item in value]
        last_error = RuntimeError("Respuesta de embeddings inválida.")
    raise RuntimeError("Ollama no generó embeddings.") from last_error


class Embedder:
    """Intenta Ollama; si falla, usa el vectorizador local."""

    def __init__(self, url: str | None = None, model: str | None = None,
                 enabled: bool | None = None):
        self.url = (url or os.getenv("OLLAMA_URL") or "http://127.0.0.1:11434").rstrip("/")
        self.model = model or os.getenv("JARVIS_EMBED_MODEL") or "nomic-embed-text"
        if enabled is None:
            enabled = (os.getenv("JARVIS_EMBED") or "auto").strip().lower() not in {
                "0", "off", "false", "no", "disable", "disabled",
            }
        self.enabled = enabled
        self.keep_alive = os.getenv("JARVIS_OLLAMA_KEEP_ALIVE") or "5m"

    def embed(self, text: str) -> list[float]:
        global _OLLAMA_AVAILABLE, _OLLAMA_CHECKED_AT
        if not self.enabled:
            return hashing_embed(text)
        now = time.monotonic()
        if _OLLAMA_AVAILABLE is False and now - _OLLAMA_CHECKED_AT < _OLLAMA_FAILURE_TTL:
            return hashing_embed(text)
        try:
            vector = _ollama_embedding(text, self.url, self.model, self.keep_alive)
        except RuntimeError:
            _OLLAMA_AVAILABLE = False
            _OLLAMA_CHECKED_AT = now
            return hashing_embed(text)
        _OLLAMA_AVAILABLE = True
        return vector


def _cosine(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    norm_left = math.sqrt(sum(a * a for a in left))
    norm_right = math.sqrt(sum(b * b for b in right))
    if not norm_left or not norm_right:
        return 0.0
    return dot / (norm_left * norm_right)


class MemoryStore:
    def __init__(self, path: str | Path | None = None, embedder: Embedder | None = None):
        self.path = Path(path or MEMORY_FILE)
        self.embedder = embedder or Embedder()

    def _load(self) -> list[dict]:
        try:
            data = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return []
        raw = data.get("entries", []) if isinstance(data, dict) else data
        if not isinstance(raw, list):
            return []
        entries = []
        for item in raw:
            if isinstance(item, str):
                item = {"text": item, "ts": 0, "embedding": None}
            if not isinstance(item, dict):
                continue
            text = item.get("text")
            if not isinstance(text, str) or not text.strip() or len(text) > 4000:
                continue
            embedding = item.get("embedding")
            if not isinstance(embedding, list):
                embedding = None
            entries.append({
                "text": text.strip(),
                "ts": int(item.get("ts") or 0),
                "embedding": embedding,
            })
        return entries

    def _save(self, entries: list[dict]) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {"version": 2, "entries": entries}
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False) + "\n", encoding="utf-8")
        tmp.chmod(0o600)
        tmp.replace(self.path)
        self.path.chmod(0o600)

    def count(self) -> int:
        with MEMORY_LOCK:
            return len(self._load())

    def add(self, text: str) -> dict:
        text = (text or "").strip()
        if not text:
            raise ValueError("text vacío.")
        if len(text) > 2000:
            raise ValueError("Memoria demasiado larga.")
        with MEMORY_LOCK:
            entries = self._load()
            if any(entry["text"] == text for entry in entries):
                return {"ok": True, "count": len(entries), "duplicate": True}
            entries.append({"text": text, "ts": int(time.time()),
                            "embedding": self.embedder.embed(text)})
            limit = max(10, int(os.getenv("JARVIS_MEMORY_MAX", "500")))
            entries = entries[-limit:]
            self._save(entries)
            return {"ok": True, "count": len(entries), "duplicate": False}

    def search(self, query: str, limit: int = 5) -> list[dict]:
        query = (query or "").strip()
        if not query:
            return []
        limit = max(1, min(int(limit or 5), 20))
        with MEMORY_LOCK:
            entries = self._load()
            if not entries:
                return []
            query_vector = self.embedder.embed(query)
            dirty = False
            scored = []
            for entry in entries:
                vector = entry.get("embedding")
                if not isinstance(vector, list) or len(vector) != len(query_vector):
                    vector = self.embedder.embed(entry["text"])
                    entry["embedding"] = vector
                    dirty = True
                scored.append({
                    "text": entry["text"],
                    "ts": entry.get("ts", 0),
                    "score": round(_cosine(query_vector, vector), 4),
                })
            if dirty:
                self._save(entries)
            scored.sort(key=lambda item: item["score"], reverse=True)
            return scored[:limit]

    def recall(self, query: str, limit: int = 3, min_score: float = 0.15) -> list[str]:
        try:
            results = self.search(query, limit=limit)
        except (OSError, ValueError):
            return []
        return [item["text"] for item in results if item["score"] >= min_score]

    def list_entries(self, limit: int = 100) -> list[dict]:
        limit = max(1, min(int(limit or 100), 500))
        with MEMORY_LOCK:
            entries = self._load()
        items = [{"text": entry["text"], "ts": int(entry.get("ts", 0))}
                 for entry in reversed(entries)]
        return items[:limit]

    def delete(self, text: str) -> dict:
        text = (text or "").strip()
        if not text:
            raise ValueError("text vacío.")
        with MEMORY_LOCK:
            entries = self._load()
            kept = [entry for entry in entries if entry["text"] != text]
            if len(kept) == len(entries):
                return {"ok": False, "count": len(entries), "deleted": False}
            self._save(kept)
            return {"ok": True, "count": len(kept), "deleted": True}

    def clear(self) -> dict:
        with MEMORY_LOCK:
            self._save([])
        return {"ok": True, "count": 0, "cleared": True}
