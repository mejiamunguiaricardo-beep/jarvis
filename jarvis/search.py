"""Búsqueda web con respaldo cloud opcional (local-first).

Orden por defecto (``JARVIS_SEARCH=auto``):

1. **SearXNG local** (``SEARXNG_URL``) — siempre primero, no consume cuota.
2. **Tavily** (``TAVILY_API_KEY``) — solo si hay clave.
3. **Brave Search** (``BRAVE_API_KEY``) — solo si hay clave.

Si el proveedor principal falla o está vacío, se intenta el siguiente. Si
todos fallan, se lanza :class:`SearchError` con un mensaje accionable.
``JARVIS_SEARCH`` puede forzar un proveedor (``searxng``/``tavily``/``brave``)
o desactivar la búsqueda (``off``).

Las claves viven solo en el entorno (las carga ``jarvis.envfile`` desde
``.env``); nunca se envían al navegador ni aparecen en ``/api/health``.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass

TIMEOUT = 8
MAX_QUERY = 400
MAX_TITLE = 180
MAX_SNIPPET = 1200
PROVIDERS = ("searxng", "tavily", "brave")


class SearchError(RuntimeError):
    """La búsqueda falló o no hay ningún proveedor disponible."""


@dataclass(frozen=True)
class SearchHit:
    title: str
    url: str
    snippet: str


def _get(url: str, headers: dict | None = None) -> dict:
    request = urllib.request.Request(url, headers=headers or {"Accept": "application/json"})
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read())


def _post_json(url: str, payload: dict, headers: dict) -> dict:
    request = urllib.request.Request(
        url, data=json.dumps(payload).encode(),
        headers=headers, method="POST")
    with urllib.request.urlopen(request, timeout=TIMEOUT) as response:
        return json.loads(response.read())


def _hit(title, url, snippet) -> SearchHit | None:
    url = str(url or "").strip()
    snippet = str(snippet or "").strip()
    if not url or not snippet:
        return None
    return SearchHit(title=str(title or url)[:MAX_TITLE], url=url, snippet=snippet[:MAX_SNIPPET])


def _searxng(query: str, limit: int, searxng_url: str | None) -> list[SearchHit]:
    base = (searxng_url or os.getenv("SEARXNG_URL", "http://127.0.0.1:8080")).rstrip("/")
    url = base + "/search?" + urllib.parse.urlencode(
        {"q": query, "format": "json", "language": "es"})
    try:
        data = _get(url)
    except urllib.error.HTTPError as exc:
        if exc.code == 403:
            raise SearchError("SearXNG HTTP 403: activa el formato json en settings.yml.") from exc
        raise SearchError(f"SearXNG HTTP {exc.code}.") from exc
    hits = []
    for item in data.get("results", [])[:limit]:
        if isinstance(item, dict):
            hit = _hit(item.get("title"), item.get("url"), item.get("content"))
            if hit:
                hits.append(hit)
    return hits


def _tavily(query: str, limit: int) -> list[SearchHit]:
    key = os.getenv("TAVILY_API_KEY", "").strip()
    if not key:
        raise SearchError("falta TAVILY_API_KEY en .env.")
    data = _post_json(
        "https://api.tavily.com/search",
        {"query": query, "max_results": limit, "include_answer": False,
         "include_raw_content": False, "api_key": key},
        {"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    hits = []
    for item in data.get("results", [])[:limit]:
        if isinstance(item, dict):
            hit = _hit(item.get("title"), item.get("url"), item.get("content"))
            if hit:
                hits.append(hit)
    return hits


def _brave(query: str, limit: int) -> list[SearchHit]:
    key = os.getenv("BRAVE_API_KEY", "").strip()
    if not key:
        raise SearchError("falta BRAVE_API_KEY en .env.")
    url = "https://api.search.brave.com/res/v1/web/search?" + urllib.parse.urlencode(
        {"q": query, "count": limit, "search_lang": "es", "safesearch": "moderate"})
    data = _get(url, {"Accept": "application/json", "X-Subscription-Token": key})
    hits = []
    for item in (data.get("web", {}).get("results") or [])[:limit]:
        if isinstance(item, dict):
            hit = _hit(item.get("title"), item.get("url"), item.get("description"))
            if hit:
                hits.append(hit)
    return hits


def search_status() -> dict:
    """Configuración de cada proveedor para ``/api/health`` (sin secretos)."""
    return {
        "mode": os.getenv("JARVIS_SEARCH", "auto").strip().lower() or "auto",
        "searxng": True,
        "tavily": bool(os.getenv("TAVILY_API_KEY", "").strip()),
        "brave": bool(os.getenv("BRAVE_API_KEY", "").strip()),
    }


def _chain(mode: str) -> list[str]:
    if mode == "auto":
        chain = ["searxng"]
        if os.getenv("TAVILY_API_KEY", "").strip():
            chain.append("tavily")
        if os.getenv("BRAVE_API_KEY", "").strip():
            chain.append("brave")
        return chain
    if mode in PROVIDERS:
        return [mode]
    raise SearchError(f"JARVIS_SEARCH inválido: {mode}. Usa auto, searxng, tavily, brave u off.")


def search_web(query: str, limit: int = 4, searxng_url: str | None = None) -> list[SearchHit]:
    """Devuelve resultados de búsqueda; lanza :class:`SearchError` si no hay ninguno."""
    query = str(query or "").strip()[:MAX_QUERY]
    if not query:
        raise SearchError("consulta vacía.")
    mode = os.getenv("JARVIS_SEARCH", "auto").strip().lower() or "auto"
    if mode == "off":
        raise SearchError("búsqueda desactivada (JARVIS_SEARCH=off).")
    chain = _chain(mode)
    if not chain:
        raise SearchError("no hay búsqueda disponible: inicia SearXNG o agrega "
                          "TAVILY_API_KEY / BRAVE_API_KEY en .env.")
    limit = max(1, min(int(limit or 4), 10))
    errors: list[str] = []
    any_empty = False
    for name in chain:
        try:
            if name == "searxng":
                hits = _searxng(query, limit, searxng_url)
            elif name == "tavily":
                hits = _tavily(query, limit)
            else:
                hits = _brave(query, limit)
        except SearchError as exc:
            errors.append(f"{name}: {exc}")
        except urllib.error.HTTPError as exc:
            errors.append(f"{name}: HTTP {exc.code}")
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, OSError) as exc:
            errors.append(f"{name}: {exc}")
        else:
            if hits:
                return hits
            any_empty = True
    if any_empty:
        return []
    if errors:
        raise SearchError("ningún proveedor respondió (" + "; ".join(errors) +
                          "). Inicia SearXNG o agrega TAVILY_API_KEY / BRAVE_API_KEY en .env.")
    return []
